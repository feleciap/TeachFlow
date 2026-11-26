from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.schemas.user import UserCreate


class UserRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self,user_id: int,) -> User | None:

        stmt = select(User).where(User.id == user_id)

        result = await self.session.execute(stmt)

        return result.scalar_one_or_none()

    async def get_by_telegram_id(self, telegram_id: int,) -> User | None:
        stmt = select(User).where(User.telegram_id == telegram_id)

        result = await self.session.execute(stmt)

        return result.scalar_one_or_none()

    async def get_by_email(self, email: str,) -> User | None:
        stmt = select(User).where(User.email == email)

        result = await self.session.execute(stmt)

        return result.scalar_one_or_none()

    async def create(self, user_data: UserCreate,) -> User:
        user = User(
            telegram_id=user_data.telegram_id,
            username=user_data.username,
            first_name=user_data.first_name,
            last_name=user_data.last_name,
        )

        self.session.add(user)

        await self.session.commit()
        await self.session.refresh(user)

        return user

    async def create_email_user(
        self,
        email: str,
        password_hash: str,
        first_name: str,
        last_name: str | None,
        role: str,
    ) -> User:
        user = User(
            email=email,
            password_hash=password_hash,
            first_name=first_name,
            last_name=last_name,
            role=role,
        )

        self.session.add(user)

        await self.session.commit()
        await self.session.refresh(user)

        return user

    async def save(self, user: User,) -> User:
        self.session.add(user)

        await self.session.commit()
        await self.session.refresh(user)

        return user




# from sqlalchemy import select
# from sqlalchemy.ext.asyncio import AsyncSession

# from app.models.user import User
# from app.schemas.user import UserCreate


# class UserRepository:
#     def __init__(self, session: AsyncSession):
#         self.session = session

#     async def get_by_id(self,user_id: int,) -> User | None:

#         stmt = select(User).where(User.id == user_id)

#         result = await self.session.execute(stmt)

#         return result.scalar_one_or_none()

#     async def get_by_telegram_id(self, telegram_id: int,) -> User | None:
#         stmt = select(User).where(User.telegram_id == telegram_id)

#         result = await self.session.execute(stmt)

#         return result.scalar_one_or_none()
    
#     async def create(self, user_data: UserCreate,) -> User:
#         user = User(
#             telegram_id=user_data.telegram_id,
#             username=user_data.username,
#             first_name=user_data.first_name,
#             last_name=user_data.last_name,
#         )

#         self.session.add(user)

#         await self.session.commit()
#         await self.session.refresh(user)

#         return user
    
