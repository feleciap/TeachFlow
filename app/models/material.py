from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base

# Кто видит папку: только команда учителя / все подтверждённые родители / родители выбранных учеников.
VISIBILITY_STAFF = "staff"
VISIBILITY_ALL = "all"
VISIBILITY_SELECTED = "selected"
VISIBILITIES = (VISIBILITY_STAFF, VISIBILITY_ALL, VISIBILITY_SELECTED)


class MaterialFolder(Base):
    __tablename__ = "material_folders"

    id: Mapped[int] = mapped_column(primary_key=True)

    workspace_id: Mapped[int] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), index=True)

    parent_id: Mapped[int | None] = mapped_column(
        ForeignKey("material_folders.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )

    name: Mapped[str] = mapped_column(String(100))

    visibility: Mapped[str] = mapped_column(String(16), default=VISIBILITY_STAFF)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class MaterialAccess(Base):
    """Для visibility="selected": ученики, чьи родители видят папку."""

    __tablename__ = "material_access"

    folder_id: Mapped[int] = mapped_column(ForeignKey("material_folders.id", ondelete="CASCADE"), primary_key=True)

    student_id: Mapped[int] = mapped_column(ForeignKey("students.id", ondelete="CASCADE"), primary_key=True)


class MaterialItem(Base):
    """Ссылка (kind="link") или загруженный файл (kind="file")."""

    __tablename__ = "material_items"

    id: Mapped[int] = mapped_column(primary_key=True)

    workspace_id: Mapped[int] = mapped_column(ForeignKey("workspaces.id", ondelete="CASCADE"), index=True)

    folder_id: Mapped[int] = mapped_column(ForeignKey("material_folders.id", ondelete="CASCADE"), index=True)

    kind: Mapped[str] = mapped_column(String(8))

    title: Mapped[str] = mapped_column(String(150))

    url: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Для файлов: имя на диске (случайное), исходное имя и размер. Путь пользователь не задаёт.
    stored_name: Mapped[str | None] = mapped_column(String(64), nullable=True)

    file_name: Mapped[str | None] = mapped_column(String(200), nullable=True)

    size: Mapped[int | None] = mapped_column(nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
