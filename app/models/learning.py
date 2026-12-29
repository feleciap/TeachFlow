from datetime import date, datetime

from sqlalchemy import JSON, Date, DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.schedule import Lesson
from app.models.student import Student
from app.models.user import User


class Homework(Base):
    """Домашнее задание к занятию. student_id пустой: задание всем, кто записан на это занятие."""

    __tablename__ = "homework"

    id: Mapped[int] = mapped_column(primary_key=True)

    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        index=True,
    )

    lesson_id: Mapped[int] = mapped_column(
        ForeignKey("lessons.id", ondelete="CASCADE"),
        index=True,
    )

    student_id: Mapped[int | None] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"),
        nullable=True,
    )

    text: Mapped[str] = mapped_column(String(2000))

    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)

    # Фото к заданию от учителя (до 3 штук, data-URL).
    photos: Mapped[list] = mapped_column(JSON, default=list)

    created_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    lesson: Mapped[Lesson] = relationship(Lesson, lazy="joined")

    student: Mapped[Student | None] = relationship(Student, lazy="joined")


class HomeworkDone(Base):
    """Отметка «сделано» по одному ученику. Есть строка: сделано. Нет строки: не сделано."""

    __tablename__ = "homework_done"

    id: Mapped[int] = mapped_column(primary_key=True)

    homework_id: Mapped[int] = mapped_column(
        ForeignKey("homework.id", ondelete="CASCADE"),
        index=True,
    )

    student_id: Mapped[int] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"))

    marked_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    done_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # Фото выполненной работы от родителя.
    photos: Mapped[list] = mapped_column(JSON, default=list)

    __table_args__ = (UniqueConstraint("homework_id", "student_id", name="uq_homework_done"),)


class StudentMessage(Base):
    """Сообщение в переписке по ученику. Её видят сотрудники и привязанные родители."""

    __tablename__ = "student_messages"

    id: Mapped[int] = mapped_column(primary_key=True)

    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        index=True,
    )

    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"),
        index=True,
    )

    author_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    text: Mapped[str] = mapped_column(String(2000))

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    author: Mapped[User | None] = relationship(User, lazy="joined")
