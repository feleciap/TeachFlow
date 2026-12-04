from aiogram import Router
from aiogram.filters import CommandObject, CommandStart
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    Message,
    WebAppInfo,
)

from app.core.config import settings

router = Router()


@router.message(CommandStart())
async def start_handler(message: Message, command: CommandObject):
    if not settings.WEBAPP_URL:
        await message.answer("Приложение пока не подключено: не задан WEBAPP_URL.")
        return

    url = settings.WEBAPP_URL
    text = "Добро пожаловать в TeachFlow!"

    # Ссылка-приглашение: https://t.me/<бот>?start=inv_<токен>
    argument = command.args or ""

    if argument.startswith("inv_"):
        token = argument[len("inv_"):]

        # Токен состоит только из букв, цифр, «-» и «_».
        if token and all(ch.isalnum() or ch in "-_" for ch in token):
            separator = "&" if "?" in url else "?"
            url = f"{url}{separator}invite={token}"
            text = "Вас пригласили в TeachFlow. Нажмите кнопку, чтобы принять приглашение."

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Открыть TeachFlow", web_app=WebAppInfo(url=url))]
        ]
    )

    await message.answer(text, reply_markup=keyboard)
