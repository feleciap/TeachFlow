import secrets
from datetime import timedelta

from fastapi import HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.invite import Invite, InviteKind
from app.models.student import LinkStatus, ParentLink, Student
from app.models.user import User, UserRole
from app.schemas.people import (
    InviteRead,
    ParentBrief,
    ParentRequestRead,
    StudentBrief,
    StudentCreate,
    StudentRead,
    StudentUpdate,
    TeamMember,
)
from app.services.naming import contact_of, display_name, utc_now
from app.services.slots import split_child_name

MAX_OPEN_REQUESTS = 10


def _error(code: int, detail: str) -> HTTPException:
    return HTTPException(status_code=code, detail=detail)


def _parent_brief(link: ParentLink) -> ParentBrief:
    return ParentBrief(
        link_id=link.id,
        id=link.parent.id,
        name=display_name(link.parent),
        contact=contact_of(link.parent),
    )


def student_brief(student: Student) -> StudentBrief:
    return StudentBrief(id=student.id, first_name=student.first_name, last_name=student.last_name)


def invite_links(token: str) -> tuple[str | None, str | None]:
    bot_link = f"https://t.me/{settings.BOT_USERNAME}?start=inv_{token}" if settings.BOT_USERNAME else None
    web_link = f"{settings.WEBAPP_URL.rstrip('/')}/?invite={token}" if settings.WEBAPP_URL else None

    return bot_link, web_link


def _to_invite_read(invite: Invite) -> InviteRead:
    bot_link, web_link = invite_links(invite.token)

    return InviteRead(
        token=invite.token,
        kind=invite.kind,
        expires_at=invite.expires_at,
        bot_link=bot_link,
        web_link=web_link,
    )


class PeopleService:
    def __init__(self, session: AsyncSession):
        self.session = session

    # --- ученики ---

    async def _student(self, student_id: int) -> Student:
        student = await self.session.get(Student, student_id)

        if student is None:
            raise _error(status.HTTP_404_NOT_FOUND, "Student not found")

        return student

    async def _approved_links(self, student_ids: list[int] | None = None) -> list[ParentLink]:
        stmt = select(ParentLink).where(ParentLink.status == LinkStatus.APPROVED.value)

        if student_ids is not None:
            stmt = stmt.where(ParentLink.student_id.in_(student_ids))

        return list((await self.session.execute(stmt)).scalars().unique())

    async def list_students(self, include_archived: bool) -> list[StudentRead]:
        stmt = select(Student).order_by(Student.first_name, Student.last_name)

        if not include_archived:
            stmt = stmt.where(Student.archived.is_(False))

        students = list((await self.session.execute(stmt)).scalars())

        by_student: dict[int, list[ParentBrief]] = {}

        for link in await self._approved_links([student.id for student in students]):
            by_student.setdefault(link.student_id, []).append(_parent_brief(link))

        return [self._to_read(student, by_student.get(student.id, [])) for student in students]

    @staticmethod
    def _to_read(student: Student, parents: list[ParentBrief]) -> StudentRead:
        return StudentRead(
            id=student.id,
            first_name=student.first_name,
            last_name=student.last_name,
            birth_year=student.birth_year,
            staff_note=student.staff_note,
            archived=student.archived,
            parents=parents,
        )

    async def get_student_read(self, student_id: int) -> StudentRead:
        student = await self._student(student_id)
        links = await self._approved_links([student.id])

        return self._to_read(student, [_parent_brief(link) for link in links])

    async def create_student(self, data: StudentCreate) -> StudentRead:
        student = Student(**data.model_dump())

        self.session.add(student)
        await self.session.commit()

        return self._to_read(student, [])

    async def update_student(self, student_id: int, data: StudentUpdate) -> StudentRead:
        student = await self._student(student_id)

        for field, value in data.model_dump(exclude_unset=True).items():
            # Имя нельзя обнулить, остальные поля можно очистить.
            if field == "first_name" and value is None:
                continue

            if field == "archived" and value is None:
                continue

            setattr(student, field, value)

        await self.session.commit()

        return await self.get_student_read(student_id)

    async def unlink_parent(self, student_id: int, link_id: int) -> None:
        link = await self.session.get(ParentLink, link_id)

        if link is None or link.student_id != student_id:
            raise _error(status.HTTP_404_NOT_FOUND, "Link not found")

        await self.session.delete(link)
        await self.session.commit()

    # --- приглашения ---

    async def _create_invite(
        self,
        kind: str,
        created_by: int,
        student_id: int | None,
        max_uses: int,
    ) -> InviteRead:
        invite = Invite(
            token=secrets.token_urlsafe(16),
            kind=kind,
            student_id=student_id,
            created_by=created_by,
            expires_at=utc_now() + timedelta(days=settings.INVITE_TTL_DAYS),
            max_uses=max_uses,
        )

        self.session.add(invite)
        await self.session.commit()

        return _to_invite_read(invite)

    async def create_assistant_invite(self, owner: User) -> InviteRead:
        return await self._create_invite(InviteKind.ASSISTANT.value, owner.id, None, 1)

    async def create_parent_invite(self, staff: User, student_id: int) -> InviteRead:
        await self._student(student_id)

        return await self._create_invite(InviteKind.PARENT.value, staff.id, student_id, 20)

    async def _valid_invite(self, token: str, lock: bool) -> Invite:
        stmt = select(Invite).where(Invite.token == token)

        if lock:
            stmt = stmt.with_for_update()

        invite = (await self.session.execute(stmt)).scalar_one_or_none()

        if invite is None or invite.expires_at < utc_now() or invite.uses >= invite.max_uses:
            raise _error(status.HTTP_404_NOT_FOUND, "Invite not found or expired")

        return invite

    async def preview_invite(self, token: str) -> tuple[str, str | None]:
        invite = await self._valid_invite(token, lock=False)

        student_name = None

        if invite.student_id:
            student = await self.session.get(Student, invite.student_id)
            # Только имя, без фамилии: ссылка может попасть не в те руки.
            student_name = student.first_name if student else None

        return invite.kind, student_name

    async def accept_invite(self, user: User, token: str) -> tuple[str, StudentBrief | None]:
        invite = await self._valid_invite(token, lock=True)

        if invite.kind == InviteKind.ASSISTANT.value:
            if user.role == UserRole.PARENT.value:
                user.role = UserRole.ASSISTANT.value

            invite.uses += 1
            await self.session.commit()

            return invite.kind, None

        if user.role != UserRole.PARENT.value:
            raise _error(status.HTTP_403_FORBIDDEN, "Only parents can use this invite")

        student = await self._student(invite.student_id)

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
                    parent_id=user.id,
                    student_id=student.id,
                    status=LinkStatus.APPROVED.value,
                )
            )
        else:
            existing.status = LinkStatus.APPROVED.value

        invite.uses += 1
        await self.session.commit()

        return invite.kind, student_brief(student)

    # --- запросы родителей ---

    async def create_request(self, parent: User, child_name: str) -> ParentLink:
        open_count = await self.session.scalar(
            select(func.count()).select_from(ParentLink).where(
                ParentLink.parent_id == parent.id,
                ParentLink.status == LinkStatus.PENDING.value,
            )
        )

        if (open_count or 0) >= MAX_OPEN_REQUESTS:
            raise _error(status.HTTP_429_TOO_MANY_REQUESTS, "Too many open requests")

        link = ParentLink(
            parent_id=parent.id,
            requested_name=child_name.strip(),
            status=LinkStatus.PENDING.value,
        )

        self.session.add(link)
        await self.session.commit()

        return link

    async def my_students(self, parent: User) -> tuple[list[StudentBrief], list[ParentLink]]:
        links = list(
            (
                await self.session.execute(
                    select(ParentLink)
                    .where(ParentLink.parent_id == parent.id)
                    .order_by(ParentLink.id)
                )
            )
            .scalars()
            .unique()
        )

        students = [
            student_brief(link.student)
            for link in links
            if link.status == LinkStatus.APPROVED.value and link.student and not link.student.archived
        ]
        requests = [
            link
            for link in links
            if link.status in (LinkStatus.PENDING.value, LinkStatus.REJECTED.value) and link.student_id is None
        ]

        return students, requests

    async def cancel_request(self, parent: User, link_id: int) -> None:
        link = await self.session.get(ParentLink, link_id)

        if (
            link is None
            or link.parent_id != parent.id
            or link.status == LinkStatus.APPROVED.value
        ):
            raise _error(status.HTTP_404_NOT_FOUND, "Request not found")

        await self.session.delete(link)
        await self.session.commit()

    async def pending_requests(self) -> list[ParentRequestRead]:
        links = (
            await self.session.execute(
                select(ParentLink)
                .where(
                    ParentLink.status == LinkStatus.PENDING.value,
                    ParentLink.student_id.is_(None),
                )
                .order_by(ParentLink.id)
            )
        ).scalars().unique()

        return [
            ParentRequestRead(
                id=link.id,
                parent=_parent_brief(link),
                requested_name=link.requested_name,
                created_at=link.created_at,
            )
            for link in links
        ]

    async def _open_request(self, link_id: int) -> ParentLink:
        link = await self.session.get(ParentLink, link_id)

        if link is None or link.status != LinkStatus.PENDING.value or link.student_id is not None:
            raise _error(status.HTTP_404_NOT_FOUND, "Request not found")

        return link

    async def approve_request(self, link_id: int, student_id: int | None) -> StudentRead:
        link = await self._open_request(link_id)

        if student_id is None:
            first_name, last_name = split_child_name(link.requested_name or "")

            if not first_name:
                raise _error(status.HTTP_400_BAD_REQUEST, "Request has no name")

            student = Student(first_name=first_name, last_name=last_name)
            self.session.add(student)
            await self.session.flush()
        else:
            student = await self._student(student_id)

        duplicate = (
            await self.session.execute(
                select(ParentLink).where(
                    ParentLink.parent_id == link.parent_id,
                    ParentLink.student_id == student.id,
                )
            )
        ).scalar_one_or_none()

        if duplicate is not None:
            # Родитель уже привязан к этому ученику: запрос просто закрываем.
            duplicate.status = LinkStatus.APPROVED.value
            await self.session.delete(link)
        else:
            link.student_id = student.id
            link.status = LinkStatus.APPROVED.value

        try:
            await self.session.commit()
        except IntegrityError:
            await self.session.rollback()
            raise _error(status.HTTP_409_CONFLICT, "Already linked")

        return await self.get_student_read(student.id)

    async def reject_request(self, link_id: int) -> None:
        link = await self._open_request(link_id)
        link.status = LinkStatus.REJECTED.value

        await self.session.commit()

    # --- команда ---

    async def team(self, users: list[User]) -> list[TeamMember]:
        return [
            TeamMember(
                id=user.id,
                name=display_name(user),
                contact=contact_of(user),
                role=UserRole(user.role),
            )
            for user in users
        ]

    async def remove_assistant(self, user_id: int) -> None:
        user = await self.session.get(User, user_id)

        if user is None or user.role != UserRole.ASSISTANT.value:
            raise _error(status.HTTP_404_NOT_FOUND, "Assistant not found")

        user.role = UserRole.PARENT.value
        await self.session.commit()
