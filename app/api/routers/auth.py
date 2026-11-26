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
from app.schemas.auth import (
    EmailLink,
    EmailLogin,
    EmailRegister,
    LogoutRequest,
    RefreshRequest,
    TelegramAuth,
    TokenResponse,
)
from app.schemas.user import UserCreate, UserRead
from app.services.login_limiter import LoginLimiter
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


@router.post(
    "/email/register",
    response_model=TokenResponse,
    status_code=status.HTTP_201_CREATED,
)
async def email_register(
    data: EmailRegister,
    db: AsyncSession = Depends(get_db),
):
    service = UserService(db)

    try:
        user = await service.register_email(data)
    except EmailAlreadyTaken:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email already registered",
        )

    return _issue_tokens(user)


@router.post("/email/login", response_model=TokenResponse,)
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


@router.post("/email/link", response_model=UserRead,)
async def email_link(
    data: EmailLink,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = UserService(db)

    try:
        return await service.link_email(current_user, data.email, data.password)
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



# from fastapi import APIRouter, Depends, HTTPException
# from sqlalchemy.ext.asyncio import AsyncSession

# # from app.core.security import (create_access_token, create_refresh_token, decode_access_token)
# from app.core.security import (
#     create_access_token,
#     create_refresh_token,
#     decode_refresh_token,
# )
# from app.database.session import get_db
# from app.schemas.auth import (TelegramAuth, TokenResponse, RefreshRequest, LogoutRequest)
# from app.schemas.user import UserCreate
# from app.services.user_service import UserService
# from app.services.token_blacklist import (TokenBlacklistService,)


# router = APIRouter(
#     prefix="/auth",
#     tags=["Auth"],
# )

# @router.post("/telegram", response_model=TokenResponse,)
# async def telegram_auth(
#     auth_data: TelegramAuth,
#     db: AsyncSession = Depends(get_db),
# ):
#     service = UserService(db)

#     user = await service.get_or_create_user(
#         UserCreate(
#             telegram_id=auth_data.telegram_id,
#             username=auth_data.username,
#             first_name=auth_data.first_name,
#             last_name=auth_data.last_name,
#         )
#     )

#     payload = {
#         "sub": str(user.id),
#         "telegram_id": user.telegram_id
#     }

#     access_token = create_access_token(
#         payload
#     )

#     refresh_token = create_refresh_token(
#         payload
#     )

#     return TokenResponse(access_token=access_token, refresh_token=refresh_token,)

# @router.post("/refresh", response_model=TokenResponse,)
# async def refresh_tokens(request: RefreshRequest,):
#     payload = decode_refresh_token(request.refresh_token)
    

#     if not payload:
#         raise HTTPException(
#             status_code=401,
#             detail="Invalid refresh token",
#         )
    
#     is_blacklisted = await TokenBlacklistService.is_blacklisted(request.refresh_token)

#     if is_blacklisted:
#         raise HTTPException(
#             status_code=401,
#             detail="Token revoked",
#         )

#     if payload.get("type") != "refresh":
#         raise HTTPException(
#             status_code=401,
#             detail="Invalid token type",
#         )
    

#     token_data = {
#         "sub": payload["sub"],
#         "telegram_id": payload["telegram_id"],
#     }

#     access_token = create_access_token(
#         token_data
#     )

#     refresh_token = create_refresh_token(
#         token_data
#     )

#     return TokenResponse(
#         access_token=access_token,
#         refresh_token=refresh_token,
#     )

# @router.post("/logout")
# async def logout(request: LogoutRequest,):
#     await TokenBlacklistService.blacklist_token(
#         request.refresh_token
#     )

#     return {
#         "detail": "Logged out",
#     }