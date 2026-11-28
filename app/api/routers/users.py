from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.session import get_db
from app.schemas.user import RoleUpdate, UserRead
from app.services.user_service import RoleAlreadySet, UserService
from app.api.dependencies.auth import (get_current_user)
from app.models.user import User


router = APIRouter(
    prefix="/users",
    tags=["Users"],
)

# Раньше здесь был открытый POST /users/, который по telegram_id создавал
# пользователя и отдавал его данные без авторизации. Пользователи теперь
# создаются только через /auth/*.

@router.get("/me", response_model=UserRead,)
async def get_me(
    current_user: User = Depends(
        get_current_user
    ),
):
    return current_user


@router.patch("/me/role", response_model=UserRead,)
async def set_my_role(
    data: RoleUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    service = UserService(db)

    try:
        return await service.set_role(current_user, data.role)
    except RoleAlreadySet:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Role is already set",
        )



# from aiogram import Router
# from aiogram.filters import CommandStart
# from aiogram.types import (
#     Message,
#     InlineKeyboardMarkup,
#     InlineKeyboardButton,
#     WebAppInfo,
# )

# from app.core.config import settings

# router = Router()


# @router.message(CommandStart())
# async def start_handler(message: Message):
#     if not settings.WEBAPP_URL:
#         await message.answer(
#             "Приложение пока не подключено: не задан WEBAPP_URL."
#         )
#         return

#     keyboard = InlineKeyboardMarkup(
#         inline_keyboard=[
#             [
#                 InlineKeyboardButton(
#                     text="Open TeachFlow",
#                     web_app=WebAppInfo(url=settings.WEBAPP_URL),
#                 )
#             ]
#         ]
#     )

#     await message.answer(
#         "Добро пожаловать в TeachFlow!",
#         reply_markup=keyboard,
#     )
















# from fastapi import APIRouter, Depends, HTTPException, status
# from sqlalchemy.ext.asyncio import AsyncSession

# from app.database.session import get_db
# from app.schemas.user import RoleUpdate, UserRead
# from app.services.user_service import RoleAlreadySet, UserService
# from app.api.dependencies.auth import (get_current_user)
# from app.models.user import User


# router = APIRouter(
#     prefix="/users",
#     tags=["Users"],
# )

# # Раньше здесь был открытый POST /users/, который по telegram_id создавал
# # пользователя и отдавал его данные без авторизации. Пользователи теперь
# # создаются только через /auth/*.

# @router.get("/me", response_model=UserRead,)
# async def get_me(
#     current_user: User = Depends(
#         get_current_user
#     ),
# ):
#     return current_user


# @router.patch("/me/role", response_model=UserRead,)
# async def set_my_role(
#     data: RoleUpdate,
#     current_user: User = Depends(get_current_user),
#     db: AsyncSession = Depends(get_db),
# ):
#     service = UserService(db)

#     try:
#         return await service.set_role(current_user, data.role)
#     except RoleAlreadySet:
#         raise HTTPException(
#             status_code=status.HTTP_409_CONFLICT,
#             detail="Role is already set",
#         )



# from fastapi import APIRouter, Depends
# from sqlalchemy.ext.asyncio import AsyncSession

# from app.database.session import get_db
# from app.schemas.user import UserCreate, UserRead
# from app.services.user_service import UserService
# from app.api.dependencies.auth import (get_current_user)
# from app.models.user import User


# router = APIRouter(
#     prefix="/users",
#     tags=["Users"],
# )

# @router.post("/",response_model=UserRead,)
# async def create_user(
#     user_data: UserCreate,
#     db: AsyncSession = Depends(get_db),
# ):
#     service = UserService(db)

#     return await service.get_or_create_user(user_data)

# @router.get("/me", response_model=UserRead,)
# async def get_me(
#     current_user: User = Depends(
#         get_current_user
#     ),
# ):
#     return current_user