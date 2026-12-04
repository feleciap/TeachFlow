import asyncio

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.owner import is_owner
from app.core.passwords import hash_password, verify_password
from app.models.user import User, UserRole
from app.repositories.user_repo import UserRepository
from app.schemas.user import UserCreate


class EmailAlreadyTaken(Exception):
    pass


class EmailAlreadyLinked(Exception):
    pass


# Хеш-заглушка: проверяем пароль и для несуществующей почты,
# чтобы по времени ответа нельзя было понять, есть ли такой аккаунт.
_DUMMY_HASH = hash_password("teachflow-dummy-password")


class UserService:
    def __init__(self, session: AsyncSession):
        self.repository = UserRepository(session)

    async def _promote_owner(self, user: User) -> User:
        """Владелец определяется только по .env и только по подтверждённым данным."""
        if user.role != UserRole.TEACHER.value and is_owner(
            user.email,
            user.telegram_id,
            settings.OWNER_EMAIL,
            settings.OWNER_TELEGRAM_ID,
        ):
            user.role = UserRole.TEACHER.value

            return await self.repository.save(user)

        return user

    async def get_or_create_user(self, user_data: UserCreate) -> User:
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

            return await self._promote_owner(user)

        try:
            user = await self.repository.add(
                User(
                    telegram_id=user_data.telegram_id,
                    username=user_data.username,
                    first_name=user_data.first_name,
                    last_name=user_data.last_name,
                    role=UserRole.PARENT.value,
                )
            )
        except IntegrityError:
            # Два первых входа одного человека пришли одновременно: берём созданного.
            await self.repository.session.rollback()
            user = await self.repository.get_by_telegram_id(user_data.telegram_id)

            if user is None:
                raise

        return await self._promote_owner(user)

    @staticmethod
    async def hash(password: str) -> str:
        return await asyncio.to_thread(hash_password, password)

    async def email_exists(self, email: str) -> bool:
        return await self.repository.get_by_email(email) is not None

    async def create_verified_email_user(
        self,
        email: str,
        password_hash: str,
        first_name: str,
        last_name: str | None,
    ) -> User:
        """Вызывать только после проверки кода из письма."""
        try:
            user = await self.repository.add(
                User(
                    email=email,
                    password_hash=password_hash,
                    first_name=first_name,
                    last_name=last_name,
                    role=UserRole.PARENT.value,
                )
            )
        except IntegrityError:
            await self.repository.session.rollback()
            raise EmailAlreadyTaken

        return await self._promote_owner(user)

    async def authenticate_email(self, email: str, password: str) -> User | None:
        user = await self.repository.get_by_email(email)

        stored_hash = user.password_hash if user and user.password_hash else _DUMMY_HASH

        is_valid = await asyncio.to_thread(verify_password, password, stored_hash)

        if user and user.password_hash and is_valid:
            return await self._promote_owner(user)

        return None

    async def attach_verified_email(self, user: User, email: str, password_hash: str) -> User:
        """Привязать почту к Telegram-аккаунту. Вызывать только после проверки кода."""
        if user.email:
            raise EmailAlreadyLinked

        if await self.repository.get_by_email(email):
            raise EmailAlreadyTaken

        user.email = email
        user.password_hash = password_hash

        try:
            user = await self.repository.save(user)
        except IntegrityError:
            await self.repository.session.rollback()
            raise EmailAlreadyTaken

        return await self._promote_owner(user)

    async def reset_password(self, email: str, password_hash: str) -> bool:
        user = await self.repository.get_by_email(email)

        if user is None:
            return False

        user.password_hash = password_hash
        await self.repository.save(user)

        return True

    async def update_profile(self, user: User, first_name: str, last_name: str | None) -> User:
        user.first_name = first_name
        user.last_name = last_name

        return await self.repository.save(user)
