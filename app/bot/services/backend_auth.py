import httpx

from app.core.config import settings


class BackendAuthService:
    @staticmethod
    async def telegram_login(
        telegram_id: int,
        username: str | None,
        first_name: str | None,
        last_name: str | None,
    ):
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{settings.BACKEND_URL}/auth/telegram",
                json={
                    "telegram_id": telegram_id,
                    "username": username,
                    "first_name": first_name,
                    "last_name": last_name,
                },
            )

            return response.json()