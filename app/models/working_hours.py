from datetime import time

from sqlalchemy import ForeignKey, SmallInteger, Time
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class WorkingHours(Base):
    """Окно приёма учителя в определённый день недели (0 = понедельник)."""

    __tablename__ = "working_hours"

    id: Mapped[int] = mapped_column(primary_key=True)

    teacher_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
    )

    weekday: Mapped[int] = mapped_column(SmallInteger)

    start_time: Mapped[time] = mapped_column(Time)

    end_time: Mapped[time] = mapped_column(Time)
