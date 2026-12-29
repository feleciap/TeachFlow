import asyncio

from aiogram import Bot, Dispatcher
from aiogram.types import MenuButtonWebApp, WebAppInfo

from app.bot.router import router
from app.core.config import settings


async def main():
    dp = Dispatcher()
    dp.include_router(router)

    bot = Bot(
        token=settings.BOT_TOKEN,
    )

    await bot.delete_webhook()

    # Кнопка «Открыть» рядом с полем ввода всегда ведёт на текущий адрес приложения.
    if settings.WEBAPP_URL:
        await bot.set_chat_menu_button(
            menu_button=MenuButtonWebApp(text="TeachFlow", web_app=WebAppInfo(url=settings.WEBAPP_URL))
        )

    me = await bot.get_me()
    print(f"Bot @{me.username} started")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())