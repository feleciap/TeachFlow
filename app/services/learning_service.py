from datetime import date, datetime, time, timedelta

from fastapi import HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.learning import Homework, HomeworkDone, StudentMessage
from app.models.schedule import BLOCKING_STATUSES, Booking, Lesson
from app.models.student import LinkStatus, ParentLink, Student
from app.models.user import STAFF_ROLES, User, UserRole
from app.schemas.learning import (
    HomeworkCreate,
    HomeworkParentRead,
    HomeworkStaffRead,
    HomeworkUpdate,
    MessageRead,
    Recipient,
)
from app.schemas.people import StudentBrief
from app.services.naming import display_name
from app.services.schedule_service import ScheduleService

MESSAGES_PAGE = 100


def _error(code: int, detail: str) -> HTTPException:
    return HTTPException(status_code=code, detail=detail)


def _brief(student: Student) -> StudentBrief:
    return StudentBrief(id=student.id, first_name=student.first_name, last_name=student.last_name)


def _day_start(day: date) -> datetime:
    return datetime.combine(day, time.min)


class LearningService:
    def __init__(self, session: AsyncSession):
        self.session = session

    # --- общее ---

    async def _linked_student_ids(self, parent: User) -> set[int]:
        result = await self.session.execute(
            select(ParentLink.student_id).where(
                ParentLink.parent_id == parent.id,
                ParentLink.status == LinkStatus.APPROVED.value,
                ParentLink.student_id.is_not(None),
            )
        )

        return set(result.scalars())

    async def _lesson_students(self, lesson_ids: list[int]) -> dict[int, list[Student]]:
        """Ученики с действующей записью на каждое занятие."""
        if not lesson_ids:
            return {}

        result = await self.session.execute(
            select(Booking.lesson_id, Student)
            .join(Student, Booking.student_id == Student.id)
            .where(
                Booking.lesson_id.in_(lesson_ids),
                Booking.status.in_(BLOCKING_STATUSES),
                Student.archived.is_(False),
            )
            .order_by(Student.first_name, Student.id)
        )

        by_lesson: dict[int, list[Student]] = {}

        for lesson_id, student in result.all():
            by_lesson.setdefault(lesson_id, []).append(student)

        return by_lesson

    async def _recipients(self, homeworks: list[Homework]) -> dict[int, list[Student]]:
        """Кому адресовано каждое задание."""
        group_lessons = [hw.lesson_id for hw in homeworks if hw.student_id is None]
        by_lesson = await self._lesson_students(group_lessons)

        return {
            hw.id: ([hw.student] if hw.student else []) if hw.student_id else by_lesson.get(hw.lesson_id, [])
            for hw in homeworks
        }

    async def _done_pairs(self, homework_ids: list[int]) -> set[tuple[int, int]]:
        if not homework_ids:
            return set()

        result = await self.session.execute(
            select(HomeworkDone.homework_id, HomeworkDone.student_id).where(
                HomeworkDone.homework_id.in_(homework_ids)
            )
        )

        return {(homework_id, student_id) for homework_id, student_id in result.all()}

    async def _homework_in_range(self, first_day: date, last_day: date) -> list[Homework]:
        result = await self.session.execute(
            select(Homework)
            .join(Lesson, Homework.lesson_id == Lesson.id)
            .where(
                Lesson.start_at >= _day_start(first_day),
                Lesson.start_at < _day_start(last_day + timedelta(days=1)),
            )
            .order_by(Lesson.start_at.desc(), Homework.id.desc())
        )

        return list(result.scalars().unique())

    # --- задания: сотрудники ---

    async def _staff_read(self, homeworks: list[Homework]) -> list[HomeworkStaffRead]:
        recipients = await self._recipients(homeworks)
        done = await self._done_pairs([hw.id for hw in homeworks])

        return [
            HomeworkStaffRead(
                id=hw.id,
                lesson_start=hw.lesson.start_at,
                lesson_end=hw.lesson.end_at,
                lesson_title=hw.lesson.title,
                text=hw.text,
                due_date=hw.due_date,
                student=_brief(hw.student) if hw.student else None,
                recipients=[
                    Recipient(student=_brief(student), done=(hw.id, student.id) in done)
                    for student in recipients[hw.id]
                ],
            )
            for hw in homeworks
        ]

    async def list_staff(self, first_day: date, last_day: date) -> list[HomeworkStaffRead]:
        return await self._staff_read(await self._homework_in_range(first_day, last_day))

    async def _load_homework(self, homework_id: int) -> Homework:
        result = await self.session.execute(
            select(Homework)
            .where(Homework.id == homework_id)
            .execution_options(populate_existing=True)
        )
        homework = result.scalar_one_or_none()

        if homework is None:
            raise _error(status.HTTP_404_NOT_FOUND, "Homework not found")

        return homework

    async def create(self, staff: User, data: HomeworkCreate) -> HomeworkStaffRead:
        lesson = await ScheduleService(self.session).ensure_lesson(data.start)
        students = (await self._lesson_students([lesson.id])).get(lesson.id, [])

        if data.student_id is not None and data.student_id not in {s.id for s in students}:
            raise _error(status.HTTP_400_BAD_REQUEST, "Student is not in this lesson")

        if data.student_id is None and not students:
            raise _error(status.HTTP_400_BAD_REQUEST, "Lesson has no students")

        homework = Homework(
            lesson_id=lesson.id,
            student_id=data.student_id,
            text=data.text.strip(),
            due_date=data.due_date,
            created_by_id=staff.id,
        )

        self.session.add(homework)
        await self.session.commit()

        loaded = await self._load_homework(homework.id)

        return (await self._staff_read([loaded]))[0]

    async def update(self, homework_id: int, data: HomeworkUpdate) -> HomeworkStaffRead:
        homework = await self._load_homework(homework_id)

        if data.text is not None:
            homework.text = data.text.strip()

        if data.clear_due_date:
            homework.due_date = None
        elif data.due_date is not None:
            homework.due_date = data.due_date

        await self.session.commit()

        loaded = await self._load_homework(homework_id)

        return (await self._staff_read([loaded]))[0]

    async def delete(self, homework_id: int) -> None:
        homework = await self._load_homework(homework_id)

        await self.session.delete(homework)
        await self.session.commit()

    # --- задания: родитель ---

    async def list_parent(
        self,
        parent: User,
        first_day: date,
        last_day: date,
    ) -> list[HomeworkParentRead]:
        linked = await self._linked_student_ids(parent)

        if not linked:
            return []

        homeworks = [
            hw
            for hw in await self._homework_in_range(first_day, last_day)
            if hw.student_id is None or hw.student_id in linked
        ]
        recipients = await self._recipients(homeworks)
        done = await self._done_pairs([hw.id for hw in homeworks])

        return [
            HomeworkParentRead(
                id=hw.id,
                lesson_start=hw.lesson.start_at,
                lesson_title=hw.lesson.title,
                text=hw.text,
                due_date=hw.due_date,
                student=_brief(student),
                done=(hw.id, student.id) in done,
            )
            for hw in homeworks
            for student in recipients[hw.id]
            if student.id in linked
        ]

    async def set_done(self, parent: User, homework_id: int, student_id: int, done: bool) -> None:
        if student_id not in await self._linked_student_ids(parent):
            raise _error(status.HTTP_403_FORBIDDEN, "Student is not linked")

        homework = await self._load_homework(homework_id)
        recipients = (await self._recipients([homework]))[homework.id]

        if student_id not in {student.id for student in recipients}:
            raise _error(status.HTTP_404_NOT_FOUND, "Homework not found")

        existing = (
            await self.session.execute(
                select(HomeworkDone).where(
                    HomeworkDone.homework_id == homework_id,
                    HomeworkDone.student_id == student_id,
                )
            )
        ).scalar_one_or_none()

        if done and existing is None:
            self.session.add(
                HomeworkDone(homework_id=homework_id, student_id=student_id, marked_by_id=parent.id)
            )
        elif not done and existing is not None:
            await self.session.delete(existing)

        try:
            await self.session.commit()
        except IntegrityError:
            # Отметку поставили одновременно двумя запросами: результат тот же.
            await self.session.rollback()

    # --- переписка по ученику ---

    async def _check_thread_access(self, user: User, student_id: int) -> None:
        student = await self.session.get(Student, student_id)

        if student is None:
            raise _error(status.HTTP_404_NOT_FOUND, "Student not found")

        if user.role in STAFF_ROLES:
            return

        # Чужой ученик выглядит так же, как несуществующий.
        if student_id not in await self._linked_student_ids(user):
            raise _error(status.HTTP_404_NOT_FOUND, "Student not found")

    @staticmethod
    def _message_read(message: StudentMessage, viewer: User) -> MessageRead:
        author = message.author

        return MessageRead(
            id=message.id,
            text=message.text,
            created_at=message.created_at,
            author_name=display_name(author) if author else "Удалённый пользователь",
            author_role=author.role if author else UserRole.PARENT.value,
            mine=author is not None and author.id == viewer.id,
        )

    async def list_messages(
        self,
        user: User,
        student_id: int,
        before_id: int | None,
    ) -> list[MessageRead]:
        await self._check_thread_access(user, student_id)

        stmt = select(StudentMessage).where(StudentMessage.student_id == student_id)

        if before_id is not None:
            stmt = stmt.where(StudentMessage.id < before_id)

        result = await self.session.execute(stmt.order_by(StudentMessage.id.desc()).limit(MESSAGES_PAGE))
        messages = list(result.scalars().unique())

        # Показываем от старых к новым.
        return [self._message_read(message, user) for message in reversed(messages)]

    async def post_message(self, user: User, student_id: int, text: str) -> MessageRead:
        await self._check_thread_access(user, student_id)

        message = StudentMessage(student_id=student_id, author_id=user.id, text=text.strip())

        self.session.add(message)
        await self.session.commit()

        result = await self.session.execute(
            select(StudentMessage)
            .where(StudentMessage.id == message.id)
            .execution_options(populate_existing=True)
        )

        return self._message_read(result.scalar_one(), user)

    async def delete_message(self, user: User, message_id: int) -> None:
        message = await self.session.get(StudentMessage, message_id)

        if message is None:
            raise _error(status.HTTP_404_NOT_FOUND, "Message not found")

        await self._check_thread_access(user, message.student_id)

        # Свои сообщения удаляет автор. Любые сообщения: учитель.
        if message.author_id != user.id and user.role != UserRole.TEACHER.value:
            raise _error(status.HTTP_403_FORBIDDEN, "Not enough permissions")

        await self.session.delete(message)
        await self.session.commit()
