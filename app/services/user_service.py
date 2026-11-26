import asyncio

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.passwords import hash_password, verify_password
from app.repositories.user_repo import UserRepository
from app.schemas.auth import EmailRegister
from app.schemas.user import UserCreate
from app.models.user import User, UserRole


class EmailAlreadyTaken(Exception):
    pass


class EmailAlreadyLinked(Exception):
    pass


class RoleAlreadySet(Exception):
    pass


# Хеш-заглушка: проверяем пароль и для несуществующей почты,
# чтобы по времени ответа нельзя было понять, есть ли такой аккаунт.
_DUMMY_HASH = hash_password("teachflow-dummy-password")


class UserService:
    def __init__(self, session: AsyncSession):
        self.repository = UserRepository(session)

    async def get_or_create_user(self, user_data: UserCreate,) -> User:
        user = await self.repository.get_by_telegram_id(user_data.telegram_id)

        if user:
            changed = False

            for field in ("username", "first_name", "last_name"):
                new_value = getattr(user_data, field)

                if getattr(user, field) != new_value:
                    setattr(user, field, new_value)
                    changed = True

            if changed:
                await self.repository.save(user)

            return user

        try:
            return await self.repository.create(user_data)
        except IntegrityError:
            # Два первых входа одного человека пришли одновременно: берём созданного.
            await self.repository.session.rollback()
            existing = await self.repository.get_by_telegram_id(user_data.telegram_id)

            if existing is None:
                raise

            return existing

    async def register_email(self, data: EmailRegister,) -> User:
        if await self.repository.get_by_email(data.email):
            raise EmailAlreadyTaken

        password_hash = await asyncio.to_thread(hash_password, data.password)

        try:
            return await self.repository.create_email_user(
                email=data.email,
                password_hash=password_hash,
                first_name=data.first_name,
                last_name=data.last_name,
                role=data.role.value,
            )
        except IntegrityError:
            # Кто-то успел занять почту между проверкой и записью.
            await self.repository.session.rollback()
            raise EmailAlreadyTaken

    async def authenticate_email(self, email: str, password: str,) -> User | None:
        user = await self.repository.get_by_email(email)

        stored_hash = user.password_hash if user and user.password_hash else _DUMMY_HASH

        is_valid = await asyncio.to_thread(verify_password, password, stored_hash)

        if user and user.password_hash and is_valid:
            return user

        return None

    async def link_email(self, user: User, email: str, password: str,) -> User:
        if user.email:
            raise EmailAlreadyLinked

        if await self.repository.get_by_email(email):
            raise EmailAlreadyTaken

        user.email = email
        user.password_hash = await asyncio.to_thread(hash_password, password)

        try:
            return await self.repository.save(user)
        except IntegrityError:
            await self.repository.session.rollback()
            raise EmailAlreadyTaken

    async def set_role(self, user: User, role: UserRole,) -> User:
        # Роль выбирается один раз: от неё зависит доступ к данным детей и уроков.
        if user.role is not None:
            raise RoleAlreadySet

        user.role = role.value

        return await self.repository.save(user)



# from sqlalchemy.ext.asyncio import AsyncSession

# from app.repositories.user_repo import UserRepository
# from app.schemas.user import UserCreate
# from app.models.user import User


# class UserService:
#     def __init__(self, session: AsyncSession):
#         self.repository = UserRepository(session)

#     async def get_or_create_user(self, user_data: UserCreate,) -> User:
#         user = await self.repository.get_by_telegram_id(user_data.telegram_id)

#         if user:
#             return user
        
#         return await self.repository.create(user_data)