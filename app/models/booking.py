from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, ForeignKey, Index, String, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.child import Child
from app.models.user import User


class BookingStatus(StrEnum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    DECLINED = "declined"
    CANCELLED = "cancelled"
    COMPLETED = "completed"


# Эти статусы занимают время. Отклонённая и отменённая запись время освобождает.
BLOCKING_STATUSES = (
    BookingStatus.PENDING.value,
    BookingStatus.CONFIRMED.value,
    BookingStatus.COMPLETED.value,
)


class Booking(Base):
    """Запись на занятие. Время хранится как местное время учителя, без часового пояса."""

    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(primary_key=True)

    teacher_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
    )

    client_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
    )

    child_id: Mapped[int | None] = mapped_column(
        ForeignKey("children.id", ondelete="SET NULL"),
        nullable=True,
    )

    start_at: Mapped[datetime] = mapped_column(DateTime, index=True)

    end_at: Mapped[datetime] = mapped_column(DateTime)

    status: Mapped[str] = mapped_column(
        String(20),
        default=BookingStatus.PENDING.value,
    )

    client_note: Mapped[str | None] = mapped_column(String(500), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
    )

    # joined: данные подгружаются сразу, ленивая загрузка в async недоступна.
    client: Mapped[User] = relationship(
        User,
        foreign_keys=[client_id],
        lazy="joined",
    )

    child: Mapped[Child | None] = relationship(
        Child,
        foreign_keys=[child_id],
        lazy="joined",
    )

    __table_args__ = (
        # Одно время у одного учителя не может быть занято дважды, даже при гонке запросов.
        Index(
            "uq_bookings_teacher_start_active",
            "teacher_id",
            "start_at",
            unique=True,
            postgresql_where=text("status IN ('pending', 'confirmed', 'completed')"),
        ),
    )
