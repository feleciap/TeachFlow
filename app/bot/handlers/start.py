
from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message

from app.bot.services.backend_auth import (
    BackendAuthService,
)

router = Router()


@router.message(CommandStart())
async def start_handler(
    message: Message,
):
    user = message.from_user

    auth_data = await BackendAuthService.telegram_login(
        telegram_id=user.id,
        username=user.username,
        first_name=user.first_name,
        last_name=user.last_name,
    )

    await message.answer(
        "✅ Welcome to TeachFlow!\n\n"
        f"Your account is connected.\n\n"
        f"User ID: {auth_data}"
    )