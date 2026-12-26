from datetime import datetime
from enum import StrEnum

from sqlalchemy import DateTime, ForeignKey, String, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database.base import Base
from app.models.user import User


class WorkspacePlan(StrEnum):
    TRIAL = "trial"
    ACTIVE = "active"
    EXPIRED = "expired"


class Workspace(Base):
    """Рабочее пространство одного учителя: свои ученики, расписание, задания и переписка.
    Всё остальное содержимое привязано к нему через workspace_id."""

    __tablename__ = "workspaces"

    id: Mapped[int] = mapped_column(primary_key=True)

    name: Mapped[str] = mapped_column(String(120))

    # Короткий код для ссылки родителям: t.me/<бот>?start=w_<slug> и ?join=<slug>.
    slug: Mapped[str] = mapped_column(String(32), unique=True, index=True)

    owner_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)

    # Подписка. Пока оплаты нет: только пробный период и поле тарифа на будущее.
    plan: Mapped[str] = mapped_column(String(20), default=WorkspacePlan.TRIAL.value)

    trial_ends_at: Mapped[datetime | None] = mapped_column(DateTime, nullable=True)

    # Витрина: то, что видит человек без входа.
    about: Mapped[str | None] = mapped_column(String(2000), nullable=True)

    # Цена одного занятия в рублях. Копируется в запись при её создании.
    lesson_price: Mapped[int | None] = mapped_column(nullable=True)

    city: Mapped[str | None] = mapped_column(String(100), nullable=True)

    # in_person (очно), online или both
    teaching_format: Mapped[str | None] = mapped_column(String(20), nullable=True)

    contact_phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    contact_telegram: Mapped[str | None] = mapped_column(String(32), nullable=True)
    contact_whatsapp: Mapped[str | None] = mapped_column(String(20), nullable=True)

    # Маленькое фото в виде data:image/...;base64,... (браузер сжимает его до загрузки).
    photo: Mapped[str | None] = mapped_column(Text, nullable=True)

    # Ссылки на онлайн-занятия: видеозвонок и доска. Видны участникам, гостям не показываются.
    online_link: Mapped[str | None] = mapped_column(String(500), nullable=True)

    board_link: Mapped[str | None] = mapped_column(String(500), nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())


class Membership(Base):
    """Роль человека в конкретном пространстве. Один человек может быть учителем у себя
    и родителем у другого учителя."""

    __tablename__ = "memberships"

    id: Mapped[int] = mapped_column(primary_key=True)

    workspace_id: Mapped[int] = mapped_column(
        ForeignKey("workspaces.id", ondelete="CASCADE"),
        index=True,
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        index=True,
    )

    # teacher, assistant или parent
    role: Mapped[str] = mapped_column(String(20))

    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    user: Mapped[User] = relationship(User, lazy="joined")

    workspace: Mapped[Workspace] = relationship(Workspace, lazy="joined")

    __table_args__ = (UniqueConstraint("workspace_id", "user_id", name="uq_membership"),)
