from datetime import date, datetime, time, timedelta

from fastapi import HTTPException, status
from sqlalchemy import or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.learning import Homework, HomeworkDone, StudentMessage
from app.models.schedule import BLOCKING_STATUSES, Booking, BookingStatus, Lesson
from app.models.student import LinkStatus, ParentLink, Student
from app.models.user import User, UserRole
from app.models.workspace import Membership
from app.schemas.learning import (
    HomeworkCreate,
    HomeworkParentRead,
    HomeworkStaffRead,
    HomeworkUpdate,
    MessageRead,
    Recipient,
    StudentHomework,
    StudentOverview,
)
from app.schemas.people import StudentBrief
from app.schemas.schedule import PaymentRead
from app.services.naming import display_name
from app.services.payment_service import PaymentService
from app.services.schedule_service import ScheduleService, to_booking_read

MESSAGES_PAGE = 100


def _error(code: int, detail: str) -> HTTPException:
    return HTTPException(status_code=code, detail=detail)


def _brief(student: Student) -> StudentBrief:
    return StudentBrief(id=student.id, first_name=student.first_name, last_name=student.last_name)


def _day_start(day: date) -> datetime:
    return datetime.combine(day, time.min)


class LearningService:
    """Задания и переписка ОДНОГО пространства. staff: роль человека здесь учитель или помощник."""

    def __init__(self, session: AsyncSession, ws: int):
        self.session = session
        self.ws = ws

    # --- общее ---

    async def parent_student_ids(self, user: User) -> set[int]:
        """Ученики, к которым человек привязан именно как родитель (полные права)."""
        result = await self.session.execute(
            select(ParentLink.student_id).where(
                ParentLink.workspace_id == self.ws,
                ParentLink.parent_id == user.id,
                ParentLink.status == LinkStatus.APPROVED.value,
                ParentLink.relation == "parent",
                ParentLink.student_id.is_not(None),
            )
        )

        return {student_id for student_id in result.scalars() if student_id is not None}

    async def _linked_student_ids(self, parent: User) -> set[int]:
        result = await self.session.execute(
            select(ParentLink.student_id).where(
                ParentLink.workspace_id == self.ws,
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
                Booking.workspace_id == self.ws,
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

    async def _done_rows(self, homework_ids: list[int]) -> dict[tuple[int, int], list[str]]:
        """Кто сделал: (задание, ученик) -> фото работы."""
        if not homework_ids:
            return {}

        result = await self.session.execute(
            select(HomeworkDone.homework_id, HomeworkDone.student_id, HomeworkDone.photos).where(
                HomeworkDone.homework_id.in_(homework_ids)
            )
        )

        return {(homework_id, student_id): list(photos or []) for homework_id, student_id, photos in result.all()}

    async def _done_pairs(self, homework_ids: list[int]) -> set[tuple[int, int]]:
        return set(await self._done_rows(homework_ids))

    async def _homework_in_range(self, first_day: date, last_day: date) -> list[Homework]:
        result = await self.session.execute(
            select(Homework)
            .join(Lesson, Homework.lesson_id == Lesson.id)
            .where(
                Homework.workspace_id == self.ws,
                Lesson.start_at >= _day_start(first_day),
                Lesson.start_at < _day_start(last_day + timedelta(days=1)),
            )
            .order_by(Lesson.start_at.desc(), Homework.id.desc())
        )

        return list(result.scalars().unique())

    # --- задания: сотрудники ---

    async def _staff_read(self, homeworks: list[Homework]) -> list[HomeworkStaffRead]:
        recipients = await self._recipients(homeworks)
        done = await self._done_rows([hw.id for hw in homeworks])

        return [
            HomeworkStaffRead(
                id=hw.id,
                lesson_start=hw.lesson.start_at,
                lesson_end=hw.lesson.end_at,
                lesson_title=hw.lesson.title,
                text=hw.text,
                due_date=hw.due_date,
                student=_brief(hw.student) if hw.student else None,
                photos=list(hw.photos or []),
                recipients=[
                    Recipient(
                        student=_brief(student),
                        done=(hw.id, student.id) in done,
                        answer_photos=done.get((hw.id, student.id), []),
                    )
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
            .where(Homework.id == homework_id, Homework.workspace_id == self.ws)
            .execution_options(populate_existing=True)
        )
        homework = result.scalar_one_or_none()

        if homework is None:
            raise _error(status.HTTP_404_NOT_FOUND, "Homework not found")

        return homework

    async def create(self, staff: User, data: HomeworkCreate) -> HomeworkStaffRead:
        lesson = await ScheduleService(self.session, self.ws).ensure_lesson(data.start)
        students = (await self._lesson_students([lesson.id])).get(lesson.id, [])

        if data.student_id is not None and data.student_id not in {s.id for s in students}:
            raise _error(status.HTTP_400_BAD_REQUEST, "Student is not in this lesson")

        if data.student_id is None and not students:
            raise _error(status.HTTP_400_BAD_REQUEST, "Lesson has no students")

        homework = Homework(
            workspace_id=self.ws,
            lesson_id=lesson.id,
            student_id=data.student_id,
            text=data.text.strip(),
            due_date=data.due_date,
            photos=data.photos,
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
        done = await self._done_rows([hw.id for hw in homeworks])

        return [
            HomeworkParentRead(
                id=hw.id,
                lesson_start=hw.lesson.start_at,
                lesson_title=hw.lesson.title,
                text=hw.text,
                due_date=hw.due_date,
                student=_brief(student),
                done=(hw.id, student.id) in done,
                photos=list(hw.photos or []),
                answer_photos=done.get((hw.id, student.id), []),
            )
            for hw in homeworks
            for student in recipients[hw.id]
            if student.id in linked
        ]

    async def set_done(
        self,
        parent: User,
        homework_id: int,
        student_id: int,
        done: bool,
        photos: list[str] | None = None,
    ) -> None:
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
                HomeworkDone(
                    homework_id=homework_id,
                    student_id=student_id,
                    marked_by_id=parent.id,
                    photos=photos or [],
                )
            )
        elif done and existing is not None and photos is not None:
            existing.photos = photos
        elif not done and existing is not None:
            await self.session.delete(existing)

        try:
            await self.session.commit()
        except IntegrityError:
            # Отметку поставили одновременно двумя запросами: результат тот же.
            await self.session.rollback()

    # --- страница ученика ---

    async def overview(self, user: User, staff: bool, student_id: int) -> StudentOverview:
        """Занятия, задания и оплата одного ученика. Доступ: сотрудники и привязанные родители."""
        await self._check_thread_access(user, staff, student_id)
        limited = not staff and student_id not in await self.parent_student_ids(user)

        # Постоянное время ученика: дописываем записи на ближайшие недели.
        await ScheduleService(self.session, self.ws).extend_enrollments()

        student = await self.session.get(Student, student_id)

        assert student is not None

        payment_service = PaymentService(self.session, self.ws)
        money = await payment_service.reallocate(student_id)
        await self.session.commit()
        payments = await payment_service.payments(student_id)

        bookings = list(
            (
                await self.session.execute(
                    select(Booking)
                    .join(Lesson, Booking.lesson_id == Lesson.id)
                    .where(Booking.workspace_id == self.ws, Booking.student_id == student_id)
                    .order_by(Lesson.start_at.desc(), Booking.id.desc())
                    .limit(300)
                    .execution_options(populate_existing=True)
                )
            )
            .scalars()
            .unique()
        )

        active_lessons = [b.lesson_id for b in bookings if b.status in BLOCKING_STATUSES]

        homeworks: list[Homework] = []

        if active_lessons:
            result = await self.session.execute(
                select(Homework)
                .join(Lesson, Homework.lesson_id == Lesson.id)
                .where(
                    Homework.workspace_id == self.ws,
                    Homework.lesson_id.in_(active_lessons),
                    or_(Homework.student_id.is_(None), Homework.student_id == student_id),
                )
                .order_by(Lesson.start_at.desc(), Homework.id.desc())
            )
            homeworks = list(result.scalars().unique())

        done = await self._done_rows([hw.id for hw in homeworks])

        return StudentOverview(
            student=_brief(student),
            birth_year=student.birth_year,
            staff_note=student.staff_note if staff else None,
            lessons=[to_booking_read(b, staff, hide_money=limited) for b in bookings],
            homework=[
                StudentHomework(
                    id=hw.id,
                    lesson_start=hw.lesson.start_at,
                    lesson_title=hw.lesson.title,
                    text=hw.text,
                    due_date=hw.due_date,
                    done=(hw.id, student_id) in done,
                    photos=list(hw.photos or []),
                    answer_photos=done.get((hw.id, student_id), []),
                    group=hw.student_id is None,
                )
                for hw in homeworks
            ],
            unpaid_total=0 if limited else money.debt,
            unpaid_count=0 if limited else money.unpaid_count,
            charged=0 if limited else money.charged,
            paid_total=0 if limited else money.paid_total,
            debt=0 if limited else money.debt,
            credit=0 if limited else money.credit,
            limited=limited,
            payments=[]
            if limited
            else [PaymentRead(id=p.id, amount=p.amount, note=p.note, created_at=p.created_at) for p in payments],
            package=await PaymentService(self.session, self.ws).package_summary(student_id),
        )

    # --- переписка по ученику ---

    async def _check_thread_access(self, user: User, staff: bool, student_id: int) -> None:
        student = await self.session.get(Student, student_id)

        if student is None or student.workspace_id != self.ws:
            raise _error(status.HTTP_404_NOT_FOUND, "Student not found")

        if staff:
            return

        # Чужой ученик выглядит так же, как несуществующий.
        if student_id not in await self._linked_student_ids(user):
            raise _error(status.HTTP_404_NOT_FOUND, "Student not found")

    async def _author_roles(self, messages: list[StudentMessage]) -> dict[int, str]:
        """Роль авторов именно в этом пространстве."""
        author_ids = {m.author_id for m in messages if m.author_id is not None}

        if not author_ids:
            return {}

        result = await self.session.execute(
            select(Membership.user_id, Membership.role).where(
                Membership.workspace_id == self.ws,
                Membership.user_id.in_(author_ids),
            )
        )

        return {user_id: role for user_id, role in result.all()}

    @staticmethod
    def _message_read(message: StudentMessage, viewer: User, roles: dict[int, str]) -> MessageRead:
        author = message.author

        return MessageRead(
            id=message.id,
            text=message.text,
            created_at=message.created_at,
            author_name=display_name(author) if author else "Удалённый пользователь",
            author_role=roles.get(author.id, UserRole.PARENT.value) if author else UserRole.PARENT.value,
            mine=author is not None and author.id == viewer.id,
        )

    async def list_messages(
        self,
        user: User,
        staff: bool,
        student_id: int,
        before_id: int | None,
    ) -> list[MessageRead]:
        await self._check_thread_access(user, staff, student_id)

        stmt = select(StudentMessage).where(
            StudentMessage.workspace_id == self.ws,
            StudentMessage.student_id == student_id,
        )

        if before_id is not None:
            stmt = stmt.where(StudentMessage.id < before_id)

        result = await self.session.execute(stmt.order_by(StudentMessage.id.desc()).limit(MESSAGES_PAGE))
        messages = list(result.scalars().unique())

        # Показываем от старых к новым.
        roles = await self._author_roles(messages)

        return [self._message_read(message, user, roles) for message in reversed(messages)]

    async def post_message(self, user: User, staff: bool, student_id: int, text: str) -> MessageRead:
        await self._check_thread_access(user, staff, student_id)

        if not staff and student_id not in await self.parent_student_ids(user):
            raise _error(status.HTTP_403_FORBIDDEN, "Only a parent can do this")

        message = StudentMessage(workspace_id=self.ws, student_id=student_id, author_id=user.id, text=text.strip())

        self.session.add(message)
        await self.session.commit()

        result = await self.session.execute(
            select(StudentMessage)
            .where(StudentMessage.id == message.id)
            .execution_options(populate_existing=True)
        )

        loaded = result.scalar_one()

        return self._message_read(loaded, user, await self._author_roles([loaded]))

    async def delete_message(self, user: User, staff: bool, owner: bool, message_id: int) -> None:
        message = await self.session.get(StudentMessage, message_id)

        if message is None or message.workspace_id != self.ws:
            raise _error(status.HTTP_404_NOT_FOUND, "Message not found")

        await self._check_thread_access(user, staff, message.student_id)

        # Свои сообщения удаляет автор. Любые сообщения: учитель (владелец).
        if message.author_id != user.id and not owner:
            raise _error(status.HTTP_403_FORBIDDEN, "Not enough permissions")

        await self.session.delete(message)
        await self.session.commit()
