from datetime import datetime

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, SmallInteger, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database.base import Base


class Review(Base):
    """Отзыв о учителе.

    kind="parent": написал родитель этого пространства (один отзыв на человека, его можно править).
    kind="external": учитель добавил отзыв с другой площадки: ссылкой, фото (скриншотом) или текстом.
    """

    __tablename__ = "reviews"

    id: Mapped[int] = mapped_column(primary_key=True)

    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        index=True,
    )

    # У внешних отзывов автора-пользователя нет.
    author_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )

    kind: Mapped[str] = mapped_column(String(16))

    author_name: Mapped[str] = mapped_column(String(80))

    rating: Mapped[int | None] = mapped_column(SmallInteger, nullable=True)

    text: Mapped[str | None] = mapped_column(String(2000), nullable=True)

    # Название площадки и ссылка: только для внешних отзывов.
    source: Mapped[str | None] = mapped_column(String(60), nullable=True)

    link: Mapped[str | None] = mapped_column(String(500), nullable=True)

    # Список картинок (data URL), до 3 штук.
    photos: Mapped[list] = mapped_column(JSON, default=list)

    # Скрытый отзыв видит только учитель.
    hidden: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    __table_args__ = (UniqueConstraint("workspace_id", "author_id", name="uq_reviews_workspace_author"),)
