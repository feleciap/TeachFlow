from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.student import Student
from app.models.user import User
from app.models.workspace import Workspace
from app.schemas.material import OnlineRead, OnlineStudent, OnlineUpdate
from app.services.learning_service import LearningService


class OnlineService:
    """Ссылки на видеозвонок и онлайн-доску: общие у учителя и свои у ученика."""

    def __init__(self, session: AsyncSession, ws: int):
        self.session = session
        self.ws = ws

    async def read(self, user: User, staff: bool) -> OnlineRead:
        workspace = await self.session.get(Workspace, self.ws)

        stmt = select(Student).where(Student.workspace_id == self.ws, Student.archived.is_(False))

        if not staff:
            linked = await LearningService(self.session, self.ws)._linked_student_ids(user)

            if not linked:
                return OnlineRead(online_link=None, board_link=None, students=[])

            stmt = stmt.where(Student.id.in_(linked))

        students = list((await self.session.execute(stmt.order_by(Student.first_name))).scalars())

        return OnlineRead(
            online_link=workspace.online_link if workspace else None,
            board_link=workspace.board_link if workspace else None,
            students=[
                OnlineStudent(
                    student_id=s.id,
                    name=" ".join(part for part in (s.first_name, s.last_name) if part),
                    online_link=s.online_link,
                    board_link=s.board_link,
                )
                for s in students
            ],
        )

    async def update_workspace(self, data: OnlineUpdate) -> None:
        workspace = await self.session.get(Workspace, self.ws)

        if workspace is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")

        workspace.online_link = data.online_link
        workspace.board_link = data.board_link
        await self.session.commit()

    async def update_student(self, student_id: int, data: OnlineUpdate) -> None:
        student = await self.session.get(Student, student_id)

        if student is None or student.workspace_id != self.ws:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Student not found")

        student.online_link = data.online_link
        student.board_link = data.board_link
        await self.session.commit()
