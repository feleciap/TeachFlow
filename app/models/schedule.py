from datetime import date, datetime, time

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    String,
    Time,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.student import Student
from app.models.user import User


class ScheduleSlot(Base):
    """Занятие недельного шаблона: день недели, время начала и конца, число мест."""

    __tablename__ = "schedule_slots"

    id: Mapped[int] = mapped_column(primary_key=True)

    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        index=True,
    )

    weekday: Mapped[int] = mapped_column()

    start_time: Mapped[time] = mapped_column(Time)

    end_time: Mapped[time] = mapped_column(Time)

    capacity: Mapped[int] = mapped_column(default=1)

    title: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # С какой даты шаблон создаёт занятия. Прошлое не «дорисовывается».
    valid_from: Mapped[date | None] = mapped_column(Date, nullable=True)


class DayOff(Base):
    __tablename__ = "days_off"

    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        primary_key=True,
    )

    day: Mapped[date] = mapped_column(Date, primary_key=True)

    note: Mapped[str | None] = mapped_column(String(200), nullable=True)


class Enrollment(Base):
    """Постоянное время ученика: каждую неделю в этот день и час.
    Привязано к дню недели и времени, а не к строке шаблона: шаблон при сохранении пересоздаётся."""

    __tablename__ = "enrollments"

    id: Mapped[int] = mapped_column(primary_key=True)

    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        index=True,
    )

    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"),
        index=True,
    )

    weekday: Mapped[int] = mapped_column()

    start_time: Mapped[time] = mapped_column(Time)

    # Последний день действия. None: пока учитель не открепит.
    until: Mapped[date | None] = mapped_column(Date, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    __table_args__ = (
        UniqueConstraint("student_id", "weekday", "start_time", name="uq_enrollments_student_slot"),
    )


class Lesson(Base):
    """Занятие, ставшее «настоящим»: на него записались, его отменили или учитель добавил его вручную.
    Время хранится как местное, без часового пояса."""

    __tablename__ = "lessons"

    id: Mapped[int] = mapped_column(primary_key=True)

    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        index=True,
    )

    start_at: Mapped[datetime] = mapped_column(DateTime, index=True)

    end_at: Mapped[datetime] = mapped_column(DateTime)

    capacity: Mapped[int] = mapped_column(default=1)

    title: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # "template" или "manual"
    source: Mapped[str] = mapped_column(String(20), default="template")

    cancelled: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # В одном пространстве начало занятия уникально. Это основа защиты от двойной записи.
    __table_args__ = (UniqueConstraint("workspace_id", "start_at", name="uq_lessons_workspace_start"),)


class BookingStatus:
    PENDING = "pending"
    CONFIRMED = "confirmed"
    DECLINED = "declined"
    CANCELLED = "cancelled"
    COMPLETED = "completed"


# Эти статусы занимают место. Отклонённая и отменённая запись место освобождает.
BLOCKING_STATUSES = (
    BookingStatus.PENDING,
    BookingStatus.CONFIRMED,
    BookingStatus.COMPLETED,
)


class Booking(Base):
    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(primary_key=True)

    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        index=True,
    )

    lesson_id: Mapped[int] = mapped_column(
        ForeignKey("lessons.id", ondelete="CASCADE"),
        index=True,
    )

    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"),
        index=True,
    )

    # Кто создал запись: родитель или сотрудник.
    booked_by_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    status: Mapped[str] = mapped_column(String(20), default=BookingStatus.PENDING)

    note: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Цена занятия в рублях на момент записи. Учитель может поменять её для одной записи.
    price: Mapped[int | None] = mapped_column(nullable=True)

    # Отметка «оплачено» ставит учитель вручную.
    paid: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # joined: ленивая загрузка в async недоступна.
    lesson: Mapped[Lesson] = relationship(Lesson, lazy="joined")

    student: Mapped[Student] = relationship(Student, lazy="joined")

    booked_by: Mapped[User | None] = relationship(User, lazy="joined")

    # Запись создана автоматически из «постоянного времени» ученика.
    enrollment_id: Mapped[int | None] = mapped_column(
        ForeignKey("enrollments.id", ondelete="SET NULL"),
        nullable=True,
    )

    __table_args__ = (
        # Один ученик не может занять два места на одном занятии, даже при гонке запросов.
        Index(
            "uq_bookings_lesson_student_active",
            "lesson_id",
            "student_id",
            unique=True,
            postgresql_where=text("status IN ('pending', 'confirmed', 'completed')"),
        ),
    )


class Payment(Base):
    """Деньги, которые ученик (родитель) отдал учителю. Учитель вносит вручную.
    Оплаченными считаются самые ранние занятия, пока хватает суммы."""

    __tablename__ = "payments"

    id: Mapped[int] = mapped_column(primary_key=True)

    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        index=True,
    )

    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"),
        index=True,
    )

    amount: Mapped[int] = mapped_column()

    note: Mapped[str | None] = mapped_column(String(200), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Package(Base):
    """Абонемент: ученик купил N занятий. Деньги вносятся отдельно в оплаты."""

    __tablename__ = "packages"

    id: Mapped[int] = mapped_column(primary_key=True)

    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        index=True,
    )

    student_id: Mapped[int] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"),
        index=True,
    )

    lessons: Mapped[int] = mapped_column()

    starts_on: Mapped[date] = mapped_column(Date)

    note: Mapped[str | None] = mapped_column(String(200), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
