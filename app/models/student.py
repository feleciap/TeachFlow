from datetime import datetime
from enum import StrEnum

from sqlalchemy import Boolean, DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.user import User


class Student(Base):
    """Ученик. Аккаунта у него нет: его заводит учитель, а родители привязываются к нему."""

    __tablename__ = "students"

    id: Mapped[int] = mapped_column(primary_key=True)

    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        index=True,
    )

    first_name: Mapped[str] = mapped_column(String(100))

    last_name: Mapped[str | None] = mapped_column(String(100), nullable=True)

    birth_year: Mapped[int | None] = mapped_column(nullable=True)

    # Заметка видна только учителю и помощникам.
    staff_note: Mapped[str | None] = mapped_column(String(1000), nullable=True)

    # Свои ссылки ученика: если заданы, показываются вместо общих ссылок учителя.
    online_link: Mapped[str | None] = mapped_column(String(500), nullable=True)

    board_link: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Вместо удаления ученик архивируется: история занятий остаётся.
    archived: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class LinkStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class ParentLink(Base):
    """Связь «родитель, ученик». Родитель сам пишет запрос, учитель подтверждает."""

    __tablename__ = "parent_links"

    id: Mapped[int] = mapped_column(primary_key=True)

    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        index=True,
    )

    parent_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
    )

    # Пока запрос не обработан, ученик не выбран.
    student_id: Mapped[int | None] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    # Имя ребёнка так, как его написал родитель.
    requested_name: Mapped[str | None] = mapped_column(String(200), nullable=True)

    status: Mapped[str] = mapped_column(String(20), default=LinkStatus.PENDING.value)

    # parent: полные права. child: сам ребёнок: видит ту же страницу, но без денег и без записи/отмены занятий.
    relation: Mapped[str] = mapped_column(String(10), default="parent", server_default="parent")

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    parent: Mapped[User] = relationship(User, lazy="joined")

    student: Mapped[Student | None] = relationship(Student, lazy="joined")

    __table_args__ = (
        # У NULL-значений уникальность не действует, поэтому несколько запросов без ученика допустимы.
        UniqueConstraint("parent_id", "student_id", name="uq_parent_student"),
    )
