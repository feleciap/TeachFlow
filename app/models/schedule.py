from datetime import date, datetime, time

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Index, String, Time, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.student import Student
from app.models.user import User


class ScheduleSlot(Base):
    """Занятие недельного шаблона: день недели, время начала и конца, число мест."""

    __tablename__ = "schedule_slots"

    id: Mapped[int] = mapped_column(primary_key=True)

    weekday: Mapped[int] = mapped_column()

    start_time: Mapped[time] = mapped_column(Time)

    end_time: Mapped[time] = mapped_column(Time)

    capacity: Mapped[int] = mapped_column(default=1)

    title: Mapped[str | None] = mapped_column(String(100), nullable=True)


class DayOff(Base):
    __tablename__ = "days_off"

    day: Mapped[date] = mapped_column(Date, primary_key=True)

    note: Mapped[str | None] = mapped_column(String(200), nullable=True)


class Lesson(Base):
    """Занятие, ставшее «настоящим»: на него записались, его отменили или учитель добавил его вручную.
    Время хранится как местное, без часового пояса."""

    __tablename__ = "lessons"

    id: Mapped[int] = mapped_column(primary_key=True)

    start_at: Mapped[datetime] = mapped_column(DateTime, unique=True, index=True)

    end_at: Mapped[datetime] = mapped_column(DateTime)

    capacity: Mapped[int] = mapped_column(default=1)

    title: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # "template" или "manual"
    source: Mapped[str] = mapped_column(String(20), default="template")

    cancelled: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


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

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    # joined: ленивая загрузка в async недоступна.
    lesson: Mapped[Lesson] = relationship(Lesson, lazy="joined")

    student: Mapped[Student] = relationship(Student, lazy="joined")

    booked_by: Mapped[User | None] = relationship(User, lazy="joined")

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
