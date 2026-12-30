from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, ForeignKey, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class InviteKind(StrEnum):
    ASSISTANT = "assistant"
    PARENT = "parent"


class Invite(Base):
    """Ссылка-приглашение. Помощник: одноразовая. Родитель: привязана к ученику, много раз до истечения срока."""

    __tablename__ = "invites"

    id: Mapped[int] = mapped_column(primary_key=True)

    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        index=True,
    )

    token: Mapped[str] = mapped_column(String(64), unique=True, index=True)

    kind: Mapped[str] = mapped_column(String(20))

    student_id: Mapped[int | None] = mapped_column(
        ForeignKey("students.id", ondelete="CASCADE"),
        nullable=True,
    )

    created_by: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))

    expires_at: Mapped[datetime] = mapped_column(DateTime)

    # Для приглашений к ученику: parent или child (ребёнок входит сам).
    relation: Mapped[str] = mapped_column(String(10), default="parent", server_default="parent")

    max_uses: Mapped[int] = mapped_column(default=1)

    uses: Mapped[int] = mapped_column(default=0)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
