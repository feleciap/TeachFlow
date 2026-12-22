import secrets
from datetime import timedelta

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.user import STAFF_ROLES, User, UserRole
from app.models.workspace import Membership, Workspace, WorkspacePlan
from app.schemas.workspace import WorkspaceRead, WorkspaceUpdate
from app.services.naming import utc_now


def _error(code: int, detail: str) -> HTTPException:
    return HTTPException(status_code=code, detail=detail)


def effective_plan(workspace: Workspace) -> str:
    """Пробный период, у которого вышел срок, считается истёкшим."""
    if (
        workspace.plan == WorkspacePlan.TRIAL.value
        and workspace.trial_ends_at is not None
        and workspace.trial_ends_at < utc_now()
    ):
        return WorkspacePlan.EXPIRED.value

    return workspace.plan


def join_links(slug: str) -> tuple[str | None, str | None]:
    bot_link = f"https://t.me/{settings.BOT_USERNAME}?start=w_{slug}" if settings.BOT_USERNAME else None
    web_link = f"{settings.WEBAPP_URL.rstrip('/')}/t/{slug}" if settings.WEBAPP_URL else None

    return bot_link, web_link


def to_read(membership: Membership) -> WorkspaceRead:
    workspace = membership.workspace
    bot_link, web_link = join_links(workspace.slug) if membership.role in STAFF_ROLES else (None, None)

    return WorkspaceRead(
        id=workspace.id,
        name=workspace.name,
        slug=workspace.slug,
        role=UserRole(membership.role),
        plan=effective_plan(workspace),
        trial_ends_at=workspace.trial_ends_at,
        bot_link=bot_link,
        web_link=web_link,
        about=workspace.about,
        lesson_price=workspace.lesson_price,
        city=workspace.city,
        teaching_format=workspace.teaching_format,
        contact_phone=workspace.contact_phone,
        contact_telegram=workspace.contact_telegram,
        contact_whatsapp=workspace.contact_whatsapp,
        photo=workspace.photo if membership.role in STAFF_ROLES else None,
    )


class WorkspaceService:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def memberships(self, user: User) -> list[Membership]:
        result = await self.session.execute(
            select(Membership).where(Membership.user_id == user.id).order_by(Membership.id)
        )

        return list(result.scalars().unique())

    async def update(self, workspace_id: int, data: WorkspaceUpdate) -> Workspace:
        workspace = await self.session.get(Workspace, workspace_id)

        if workspace is None:
            raise _error(status.HTTP_404_NOT_FOUND, "Workspace not found")

        # Только переданные поля: null очищает значение, пропущенное поле не трогаем.
        for field in data.model_fields_set:
            value = getattr(data, field)

            if field == "name":
                if value is not None:
                    workspace.name = value.strip()
            elif field == "slug":
                if value is not None:
                    workspace.slug = value
            else:
                setattr(workspace, field, value)

        try:
            await self.session.commit()
        except IntegrityError:
            await self.session.rollback()
            raise _error(status.HTTP_409_CONFLICT, "Link already taken")

        return workspace

    async def by_slug(self, slug: str) -> Workspace | None:
        result = await self.session.execute(select(Workspace).where(Workspace.slug == slug.strip().lower()))

        return result.scalar_one_or_none()

    async def _membership(self, workspace_id: int, user_id: int) -> Membership | None:
        result = await self.session.execute(
            select(Membership)
            .where(Membership.workspace_id == workspace_id, Membership.user_id == user_id)
            .execution_options(populate_existing=True)
        )

        return result.scalar_one_or_none()

    async def create(self, user: User, name: str) -> Membership:
        """Учитель создаёт своё пространство и получает пробный период. Одно пространство на человека."""
        existing = await self.session.scalar(select(Workspace.id).where(Workspace.owner_id == user.id))

        if existing is not None:
            raise _error(status.HTTP_409_CONFLICT, "Workspace already exists")

        workspace = Workspace(
            name=name.strip(),
            # Только буквы и цифры, подходит и для ссылки, и для параметра start в Telegram.
            slug=secrets.token_hex(5),
            owner_id=user.id,
            plan=WorkspacePlan.TRIAL.value,
            trial_ends_at=utc_now() + timedelta(days=settings.TRIAL_DAYS),
        )

        self.session.add(workspace)
        await self.session.flush()

        self.session.add(
            Membership(workspace_id=workspace.id, user_id=user.id, role=UserRole.TEACHER.value)
        )
        await self.session.commit()

        membership = await self._membership(workspace.id, user.id)

        assert membership is not None

        return membership

    async def join(self, user: User, slug: str) -> Membership:
        """Присоединиться к пространству учителя как родитель (по его общей ссылке)."""
        workspace = await self.by_slug(slug)

        if workspace is None:
            raise _error(status.HTTP_404_NOT_FOUND, "Workspace not found")

        return await self.ensure_membership(user, workspace.id, UserRole.PARENT.value)

    async def ensure_membership(self, user: User, workspace_id: int, role: str) -> Membership:
        """Есть членство: оставляем его (родителя можно повысить до помощника). Нет: создаём."""
        membership = await self._membership(workspace_id, user.id)

        if membership is not None:
            if role == UserRole.ASSISTANT.value and membership.role == UserRole.PARENT.value:
                membership.role = UserRole.ASSISTANT.value
                await self.session.commit()

            return membership

        self.session.add(Membership(workspace_id=workspace_id, user_id=user.id, role=role))

        try:
            await self.session.commit()
        except IntegrityError:
            # Ссылку открыли два раза одновременно: берём уже созданное членство.
            await self.session.rollback()

        membership = await self._membership(workspace_id, user.id)

        assert membership is not None

        return membership
