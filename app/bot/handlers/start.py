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

    # Ссылки учителя: приглашение https://t.me/<бот>?start=inv_<токен>
    # и общая ссылка для родителей https://t.me/<бот>?start=w_<код>
    argument = command.args or ""
    separator = "&" if "?" in url else "?"

    # Токен и код состоят только из букв, цифр, «-» и «_».
    def safe(value: str) -> bool:
        return bool(value) and all(ch.isalnum() or ch in "-_" for ch in value)

    if argument.startswith("inv_") and safe(argument[len("inv_"):]):
        url = f"{url}{separator}invite={argument[len('inv_'):]}"
        text = "Вас пригласили в TeachFlow. Нажмите кнопку, чтобы принять приглашение."
    elif argument.startswith("w_") and safe(argument[len("w_"):]):
        url = f"{url}{separator}join={argument[len('w_'):]}"
        text = "Вас пригласил учитель. Нажмите кнопку, чтобы записаться на занятия."

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Открыть TeachFlow", web_app=WebAppInfo(url=url))]
        ]
    )

    await message.answer(text, reply_markup=keyboard)
