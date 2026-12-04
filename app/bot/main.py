import asyncio

from aiogram import Bot, Dispatcher

from app.bot.router import router
from app.core.config import settings


async def main():
    dp = Dispatcher()
    dp.include_router(router)

    bot = Bot(
        token=settings.BOT_TOKEN,
    )

    await bot.delete_webhook()

    me = await bot.get_me()
    print(f"Bot @{me.username} started")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())