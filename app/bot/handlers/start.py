from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import (
    Message,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
    WebAppInfo,
)

from app.core.config import settings

router = Router()


@router.message(CommandStart())
async def start_handler(message: Message):
    if not settings.WEBAPP_URL:
        await message.answer(
            "Приложение пока не подключено: не задан WEBAPP_URL."
        )
        return

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Open TeachFlow",
                    web_app=WebAppInfo(url=settings.WEBAPP_URL),
                )
            ]
        ]
    )

    await message.answer(
        "Добро пожаловать в TeachFlow!",
        reply_markup=keyboard,
    )


# # from aiogram import Router
# # from aiogram.filters import CommandStart
# # from aiogram.types import Message

# # from app.bot.services.backend_auth import (
# #     BackendAuthService,
# # )

# # router = Router()


# # @router.message(CommandStart())
# # async def start_handler(message: Message):
# #     await message.answer("Welcome")

# # @router.message(CommandStart())
# # async def start_handler(
# #     message: Message,
# # ):
# #     user = message.from_user

# #     auth_data = await BackendAuthService.telegram_login(
# #         telegram_id=user.id,
# #         username=user.username,
# #         first_name=user.first_name,
# #         last_name=user.last_name,
# #     )

# #     await message.answer(
# #         "✅ Welcome to TeachFlow!\n\n"
# #         f"Your account is connected.\n\n"
# #         f"User ID: {auth_data}"
# #     )

# from aiogram import Router
# from aiogram.filters import CommandStart
# from aiogram.types import (
#     Message,
#     InlineKeyboardMarkup,
#     InlineKeyboardButton,
#     WebAppInfo,
# )

# router = Router()


# @router.message(CommandStart())
# async def start_handler(message: Message):
#     keyboard = InlineKeyboardMarkup(
#         inline_keyboard=[
#             [
#                 InlineKeyboardButton(
#                     text="Open TeachFlow",
#                     web_app=WebAppInfo(
#                         url="https://xxxxx.loca.lt"
#                     ),
#                 )
#             ]
#         ]
#     )

#     await message.answer(
#         "Добро пожаловать в TeachFlow!",
#         reply_markup=keyboard,
#     )