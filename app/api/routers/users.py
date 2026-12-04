from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import get_current_user
from app.database.session import get_db
from app.models.user import User
from app.schemas.user import ProfileUpdate, UserRead
from app.services.user_service import UserService


router = APIRouter(
    prefix="/users",
    tags=["Users"],
)

# Роль выбрать нельзя: родителем становятся по умолчанию, учитель задаётся в .env,
# помощник приходит по приглашению.


@router.get("/me", response_model=UserRead)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.patch("/me", response_model=UserRead)
async def update_me(
    data: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await UserService(db).update_profile(current_user, data.first_name, data.last_name)
