from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import get_current_user
from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
)
from app.core.telegram import verify_init_data
from app.database.session import get_db
from app.models.user import User
from app.repositories.user_repo import UserRepository
from app.core.redis import redis
from app.schemas.auth import (
    CodeSent,
    EmailCode,
    EmailLinkRequest,
    EmailLogin,
    EmailOnly,
    EmailRegister,
    LogoutRequest,
    PasswordReset,
    RefreshRequest,
    TelegramAuth,
    TokenResponse,
)
from app.schemas.user import UserCreate, UserRead
from app.services.email_sender import send_code
from app.services.login_limiter import LoginLimiter
from app.services.verification import CodeCooldown, TooManyCodes, VerificationService
from app.services.token_blacklist import TokenBlacklistService
from app.services.user_service import (
    EmailAlreadyLinked,
    EmailAlreadyTaken,
    UserService,
)


router = APIRouter(
    prefix="/auth",
    tags=["Auth"],
)


def _issue_tokens(user: User) -> TokenResponse:
    payload = {"sub": str(user.id)}

    return TokenResponse(
        access_token=create_access_token(payload),
        refresh_token=create_refresh_token(payload),
    )


@router.post("/telegram", response_model=TokenResponse,)
async def telegram_auth(
    auth_data: TelegramAuth,
    db: AsyncSession = Depends(get_db),
):
    tg_user = verify_init_data(
        auth_data.init_data,
        settings.BOT_TOKEN,
        settings.TELEGRAM_AUTH_MAX_AGE_SECONDS,
    )

    if tg_user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Telegram data",
        )

    service = UserService(db)

    user = await service.get_or_create_user(
        UserCreate(
            telegram_id=tg_user["id"],
            username=tg_user.get("username"),
            first_name=tg_user.get("first_name"),
            last_name=tg_user.get("last_name"),
        )
    )

    return _issue_tokens(user)


def _verification() -> VerificationService:
    return VerificationService(redis, settings.SECRET_KEY)


async def _send_new_code(purpose: str, email: str, payload: dict) -> None:
    try:
        code = await _verification().start(purpose, email, payload)
    except CodeCooldown:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Code already sent. Wait a minute",
        )
    except TooManyCodes:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many attempts. Try again later",
        )

    await send_code(email, code, purpose)


def _bad_code() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Invalid or expired code",
    )


@router.post(
    "/email/register",
    response_model=CodeSent,
    status_code=status.HTTP_202_ACCEPTED,
)
async def email_register(
    data: EmailRegister,
    db: AsyncSession = Depends(get_db),
):
    """Шаг 1. В базу ничего не пишется: данные ждут в Redis, пока не введён код из письма."""
    service = UserService(db)

    if await service.email_exists(data.email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    await _send_new_code(
        "register",
        data.email,
        {
            "password_hash": await service.hash(data.password),
            "first_name": data.first_name,
            "last_name": data.last_name,
        },
    )

    return CodeSent()


@router.post("/email/register/verify", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
async def email_register_verify(
    data: EmailCode,
    db: AsyncSession = Depends(get_db),
):
    """Шаг 2. Верный код создаёт аккаунт и сразу выдаёт токены."""
    payload = await _verification().verify("register", data.email, data.code)

    if payload is None:
        raise _bad_code()

    try:
        user = await UserService(db).create_verified_email_user(
            email=data.email,
            password_hash=payload["password_hash"],
            first_name=payload["first_name"],
            last_name=payload["last_name"],
        )
    except EmailAlreadyTaken:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    return _issue_tokens(user)


@router.post("/email/resend", response_model=CodeSent, status_code=status.HTTP_202_ACCEPTED)
async def email_resend(data: EmailOnly):
    """Повторно отправить код для начатой регистрации."""
    try:
        code = await _verification().resend("register", data.email)
    except CodeCooldown:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Code already sent. Wait a minute",
        )
    except TooManyCodes:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many attempts. Try again later",
        )

    if code is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Registration expired. Start again",
        )

    await send_code(data.email, code, "register")

    return CodeSent()


@router.post("/email/login", response_model=TokenResponse)
async def email_login(
    data: EmailLogin,
    db: AsyncSession = Depends(get_db),
):
    if await LoginLimiter.is_blocked(data.email):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many attempts. Try again later",
        )

    service = UserService(db)

    user = await service.authenticate_email(data.email, data.password)

    if user is None:
        await LoginLimiter.register_failure(data.email)

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Wrong email or password",
        )

    await LoginLimiter.reset(data.email)

    return _issue_tokens(user)


@router.post("/email/link", response_model=CodeSent, status_code=status.HTTP_202_ACCEPTED)
async def email_link_request(
    data: EmailLinkRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Привязать почту к Telegram-аккаунту, шаг 1: отправить код."""
    service = UserService(db)

    if current_user.email:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already set for this account",
        )

    if await service.email_exists(data.email):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    await _send_new_code(
        "link",
        data.email,
        {
            "user_id": current_user.id,
            "password_hash": await service.hash(data.password),
        },
    )

    return CodeSent()


@router.post("/email/link/verify", response_model=UserRead)
async def email_link_verify(
    data: EmailCode,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    payload = await _verification().verify("link", data.email, data.code)

    # Код должен принадлежать этому же пользователю.
    if payload is None or payload["user_id"] != current_user.id:
        raise _bad_code()

    try:
        return await UserService(db).attach_verified_email(
            current_user,
            data.email,
            payload["password_hash"],
        )
    except EmailAlreadyLinked:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already set for this account",
        )
    except EmailAlreadyTaken:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )


@router.post("/password/forgot", response_model=CodeSent, status_code=status.HTTP_202_ACCEPTED)
async def password_forgot(
    data: EmailOnly,
    db: AsyncSession = Depends(get_db),
):
    """Всегда отвечает одинаково, чтобы нельзя было узнать, есть ли такая почта."""
    if await UserService(db).email_exists(data.email):
        try:
            code = await _verification().start("reset", data.email, {})
        except (CodeCooldown, TooManyCodes):
            return CodeSent()

        await send_code(data.email, code, "reset")

    return CodeSent()


@router.post("/password/reset", response_model=CodeSent)
async def password_reset(
    data: PasswordReset,
    db: AsyncSession = Depends(get_db),
):
    if await _verification().verify("reset", data.email, data.code) is None:
        raise _bad_code()

    service = UserService(db)

    await service.reset_password(data.email, await service.hash(data.new_password))
    await LoginLimiter.reset(data.email)

    return CodeSent(detail="Password changed")


@router.post("/refresh", response_model=TokenResponse,)
async def refresh_tokens(
    request: RefreshRequest,
    db: AsyncSession = Depends(get_db),
):
    payload = decode_refresh_token(request.refresh_token)

    if not payload:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    if await TokenBlacklistService.is_blacklisted(request.refresh_token):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token revoked",
        )

    try:
        user_id = int(payload["sub"])
    except (KeyError, ValueError, TypeError):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid refresh token",
        )

    user = await UserRepository(db).get_by_id(user_id)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User not found",
        )

    # Каждый refresh-токен работает один раз: старый сразу отзываем.
    await TokenBlacklistService.blacklist_token(request.refresh_token)

    return _issue_tokens(user)


@router.post("/logout")
async def logout(request: LogoutRequest,):
    await TokenBlacklistService.blacklist_token(
        request.refresh_token
    )

    return {
        "detail": "Logged out",
    }