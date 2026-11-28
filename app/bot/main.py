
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

    # Если у бота остался вебхук (например, от прошлых экспериментов),
    # Telegram не отдаёт сообщения через polling и отвечает Conflict.
    await bot.delete_webhook()

    me = await bot.get_me()
    print(f"Bot @{me.username} started")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())


# import asyncio

# from aiogram import Bot, Dispatcher

# from app.bot.router import router
# from app.core.config import settings


# async def main():
#     bot = Bot(
#         token=settings.BOT_TOKEN,
#     )

#     dp = Dispatcher()

#     dp.include_router(router)

#     print("Bot started")

#     await dp.start_polling(bot)


# if __name__ == "__main__":
#     asyncio.run(main())


# import asyncio

# from aiogram import Bot, Dispatcher

# from app.bot.router import router
# from app.core.config import settings


# async def main():
#     dp = Dispatcher()
#     dp.include_router(router)

#     bot = Bot(
#         token=settings.BOT_TOKEN,
#     )

#     me = await bot.get_me()
#     print(f"Bot @{me.username} started")

#     await dp.start_polling(bot)


# if __name__ == "__main__":
#     asyncio.run(main())