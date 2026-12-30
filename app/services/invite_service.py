from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.invite import Invite, InviteKind
from app.models.student import LinkStatus, ParentLink, Student
from app.models.user import User, UserRole
from app.models.workspace import Membership, Workspace
from app.schemas.people import StudentBrief
from app.services.naming import utc_now
from app.services.workspace_service import WorkspaceService


def _error(code: int, detail: str) -> HTTPException:
    return HTTPException(status_code=code, detail=detail)


class InviteService:
    """Работа с приглашением по токену. Токен сам указывает на пространство."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def _valid_invite(self, token: str, lock: bool) -> Invite:
        stmt = select(Invite).where(Invite.token == token)

        if lock:
            stmt = stmt.with_for_update()

        invite = (await self.session.execute(stmt)).scalar_one_or_none()

        if invite is None or invite.expires_at < utc_now() or invite.uses >= invite.max_uses:
            raise _error(status.HTTP_404_NOT_FOUND, "Invite not found or expired")

        return invite

    async def preview(self, token: str) -> tuple[str, str | None, str, str]:
        """Вид приглашения: тип, имя ученика (только имя) и название пространства."""
        invite = await self._valid_invite(token, lock=False)
        workspace = await self.session.get(Workspace, invite.workspace_id)

        student_name = None

        if invite.student_id:
            student = await self.session.get(Student, invite.student_id)
            # Только имя, без фамилии: ссылка может попасть не в те руки.
            student_name = student.first_name if student else None

        return invite.kind, student_name, workspace.name if workspace else "", invite.relation

    async def accept(self, user: User, token: str) -> tuple[Membership, str, StudentBrief | None]:
        invite = await self._valid_invite(token, lock=True)
        workspaces = WorkspaceService(self.session)

        if invite.kind == InviteKind.ASSISTANT.value:
            membership = await workspaces.ensure_membership(
                user,
                invite.workspace_id,
                UserRole.ASSISTANT.value,
            )

            invite.uses += 1
            await self.session.commit()

            return membership, invite.kind, None

        membership = await workspaces.ensure_membership(user, invite.workspace_id, UserRole.PARENT.value)

        if membership.role != UserRole.PARENT.value:
            raise _error(status.HTTP_403_FORBIDDEN, "Only parents can use this invite")

        student = await self.session.get(Student, invite.student_id)

        if student is None or student.workspace_id != invite.workspace_id:
            raise _error(status.HTTP_404_NOT_FOUND, "Student not found")

        existing = (
            await self.session.execute(
                select(ParentLink).where(
                    ParentLink.parent_id == user.id,
                    ParentLink.student_id == student.id,
                )
            )
        ).scalar_one_or_none()

        if existing is None:
            self.session.add(
                ParentLink(
                    workspace_id=invite.workspace_id,
                    parent_id=user.id,
                    student_id=student.id,
                    status=LinkStatus.APPROVED.value,
                    relation=invite.relation,
                )
            )
        else:
            existing.status = LinkStatus.APPROVED.value

            # Права родителя не отнимаем: ссылка ребёнка только добавляет доступ, а ссылка родителя расширяет его.
            if invite.relation == "parent":
                existing.relation = "parent"

        invite.uses += 1
        await self.session.commit()

        return (
            membership,
            invite.kind,
            StudentBrief(id=student.id, first_name=student.first_name, last_name=student.last_name),
        )
