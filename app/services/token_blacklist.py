from app.core.redis import redis


class TokenBlacklistService:
    @staticmethod
    async def blacklist_token(token: str,):
        await redis.set(
            token,
            "blacklisted",
            ex=60 * 60 * 24 * 7,
        )

    @staticmethod
    async def is_blacklisted(token: str,) -> bool:
        result = await redis.get(token)

        return result is not None