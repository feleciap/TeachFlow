from enum import StrEnum

from sqlalchemy import String, BigInteger
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class UserRole(StrEnum):
    TEACHER = "teacher"
    STUDENT = "student"
    PARENT = "parent"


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

    # Есть только у тех, кто настроил вход по почте.
    email: Mapped[str | None] = mapped_column(
        String(255),
        unique=True,
        nullable=True,
        index=True,
    )

    password_hash: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
    )

    # Пока пользователь не выбрал роль, значение пустое.
    role: Mapped[str | None] = mapped_column(
        String(20),
        nullable=True,
    )

    username: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    first_name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    last_name: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )




# from sqlalchemy import String, BigInteger
# from sqlalchemy.orm import Mapped, mapped_column

# from app.database.base import Base


# class User(Base):
#     __tablename__ = "users"

#     id: Mapped[int] = mapped_column(primary_key=True)

#     telegram_id: Mapped[int] = mapped_column(
#         BigInteger,
#         unique=True,
#         nullable=False,
#         index=True,
#     )
    
#     username: Mapped[str | None] = mapped_column(
#         String(100),
#         nullable=False,
#     )

#     first_name: Mapped[str | None] = mapped_column(
#         String(100),
#         nullable=False,
#     )

#     last_name: Mapped[str | None] = mapped_column(
#         String(100),
#         nullable=False,
#     )