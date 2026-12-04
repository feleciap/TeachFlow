from datetime import datetime
from enum import StrEnum

from sqlalchemy import BigInteger, DateTime, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class UserRole(StrEnum):
    # Teacher: владелец установки, он один. Назначается только через OWNER_EMAIL / OWNER_TELEGRAM_ID в .env.
    TEACHER = "teacher"
    # Assistant: помощник, попадает в команду только по приглашению учителя.
    ASSISTANT = "assistant"
    # Parent: все остальные. Дети аккаунтов не имеют, они хранятся как Student.
    PARENT = "parent"


STAFF_ROLES = (UserRole.TEACHER.value, UserRole.ASSISTANT.value)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Есть только у тех, кто входил через Telegram.
    telegram_id: Mapped[int | None] = mapped_column(
        BigInteger,
        unique=True,
        nullable=True,
        index=True,
    )

    # Есть только у тех, кто подтвердил почту кодом из письма.
    email: Mapped[str | None] = mapped_column(
        String(255),
        unique=True,
        nullable=True,
        index=True,
    )

    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)

    role: Mapped[str] = mapped_column(
        String(20),
        default=UserRole.PARENT.value,
        server_default=UserRole.PARENT.value,
    )

    username: Mapped[str | None] = mapped_column(String(100), nullable=True)

    first_name: Mapped[str | None] = mapped_column(String(100), nullable=True)

    last_name: Mapped[str | None] = mapped_column(String(100), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
    )
