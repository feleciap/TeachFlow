from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import STAFF_ROLES, User


class UserRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, user_id: int) -> User | None:
        result = await self.session.execute(select(User).where(User.id == user_id))

        return result.scalar_one_or_none()

    async def get_by_telegram_id(self, telegram_id: int) -> User | None:
        result = await self.session.execute(
            select(User).where(User.telegram_id == telegram_id)
        )

        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> User | None:
        result = await self.session.execute(select(User).where(User.email == email))

        return result.scalar_one_or_none()

    async def list_staff(self) -> list[User]:
        result = await self.session.execute(
            select(User).where(User.role.in_(STAFF_ROLES)).order_by(User.id)
        )

        return list(result.scalars())

    async def add(self, user: User) -> User:
        self.session.add(user)

        await self.session.commit()
        await self.session.refresh(user)

        return user

    # Старое имя, его использует остальной код.
    save = add
