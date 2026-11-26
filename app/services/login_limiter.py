from app.core.redis import redis


class LoginLimiter:
    """Блокирует вход по почте на 15 минут после 5 неверных паролей подряд."""

    MAX_FAILURES = 5
    WINDOW_SECONDS = 15 * 60

    @staticmethod
    def _key(email: str) -> str:
        return f"login_failures:{email}"

    @classmethod
    async def is_blocked(cls, email: str,) -> bool:
        value = await redis.get(cls._key(email))

        return value is not None and int(value) >= cls.MAX_FAILURES

    @classmethod
    async def register_failure(cls, email: str,) -> None:
        key = cls._key(email)

        count = await redis.incr(key)

        if count == 1:
            await redis.expire(key, cls.WINDOW_SECONDS)

    @classmethod
    async def reset(cls, email: str,) -> None:
        await redis.delete(cls._key(email))
