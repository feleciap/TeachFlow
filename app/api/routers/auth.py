from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

# from app.core.security import (create_access_token, create_refresh_token, decode_access_token)
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_refresh_token,
)
from app.database.session import get_db
from app.schemas.auth import (TelegramAuth, TokenResponse, RefreshRequest, LogoutRequest)
from app.schemas.user import UserCreate
from app.services.user_service import UserService
from app.services.token_blacklist import (TokenBlacklistService,)


router = APIRouter(
    prefix="/auth",
    tags=["Auth"],
)

@router.post("/telegram", response_model=TokenResponse,)
async def telegram_auth(
    auth_data: TelegramAuth,
    db: AsyncSession = Depends(get_db),
):
    service = UserService(db)

    user = await service.get_or_create_user(
        UserCreate(
            telegram_id=auth_data.telegram_id,
            username=auth_data.username,
            first_name=auth_data.first_name,
            last_name=auth_data.last_name,
        )
    )

    payload = {
        "sub": str(user.id),
        "telegram_id": user.telegram_id
    }

    access_token = create_access_token(
        payload
    )

    refresh_token = create_refresh_token(
        payload
    )

    return TokenResponse(access_token=access_token, refresh_token=refresh_token,)

@router.post("/refresh", response_model=TokenResponse,)
async def refresh_tokens(request: RefreshRequest,):
    payload = decode_refresh_token(request.refresh_token)
    

    if not payload:
        raise HTTPException(
            status_code=401,
            detail="Invalid refresh token",
        )
    
    is_blacklisted = await TokenBlacklistService.is_blacklisted(request.refresh_token)

    if is_blacklisted:
        raise HTTPException(
            status_code=401,
            detail="Token revoked",
        )

    if payload.get("type") != "refresh":
        raise HTTPException(
            status_code=401,
            detail="Invalid token type",
        )
    

    token_data = {
        "sub": payload["sub"],
        "telegram_id": payload["telegram_id"],
    }

    access_token = create_access_token(
        token_data
    )

    refresh_token = create_refresh_token(
        token_data
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
    )

@router.post("/logout")
async def logout(request: LogoutRequest,):
    await TokenBlacklistService.blacklist_token(
        request.refresh_token
    )

    return {
        "detail": "Logged out",
    }