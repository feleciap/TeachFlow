from datetime import date, datetime, time, timedelta

from fastapi import HTTPException, status
from sqlalchemy import delete, func, select, update
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.schedule import (
    BLOCKING_STATUSES,
    Booking,
    BookingStatus,
    DayOff,
    Enrollment,
    Lesson,
    ScheduleSlot,
)
from app.models.student import LinkStatus, ParentLink, Student
from app.models.user import User
from app.models.workspace import Workspace
from app.schemas.people import StudentBrief
from app.schemas.schedule import (
    AvailabilityRead,
    BookingCreate,
    BookingRead,
    DayAvailability,
    EnrollmentCreate,
    EnrollmentRead,
    LessonCreate,
    LessonMove,
    LessonPatch,
    LessonRead,
    PaymentUpdate,
    PublicSlot,
    SlotItem,
)
from app.services.naming import display_name
from app.services.payment_service import PaymentService
from app.services.slots import (
    MAX_CAPACITY,
    LessonInfo,
    Occurrence,
    SlotTemplate,
    build_occurrences,
    can_change_status,
    intervals_overlap,
    local_now,
    seats_left,
    validate_templates,
)

MAX_RANGE_DAYS = 93
MAX_PENDING_PER_PARENT = 5
ENROLLMENT_HORIZON_DAYS = 56


def _error(code: int, detail: str) -> HTTPException:
    return HTTPException(status_code=code, detail=detail)


def _day_start(day: date) -> datetime:
    return datetime.combine(day, time.min)


def to_booking_read(booking: Booking, for_staff: bool, hide_money: bool = False) -> BookingRead:
    student = booking.student

    return BookingRead(
        id=booking.id,
        status=booking.status,
        start=booking.lesson.start_at,
        end=booking.lesson.end_at,
        lesson_title=booking.lesson.title,
        student=StudentBrief(id=student.id, first_name=student.first_name, last_name=student.last_name),
        note=booking.note,
        booked_by=display_name(booking.booked_by) if for_staff and booking.booked_by else None,
        price=None if hide_money else booking.price,
        paid=False if hide_money else booking.paid,
    )


class ScheduleService:
    """Расписание ОДНОГО пространства: ws входит в условия каждого запроса к базе."""

    def __init__(self, session: AsyncSession, ws: int):
        self.session = session
        self.ws = ws

    # --- чтение расписания ---

    async def get_slots(self) -> list[ScheduleSlot]:
        result = await self.session.execute(
            select(ScheduleSlot)
            .where(ScheduleSlot.workspace_id == self.ws)
            .order_by(ScheduleSlot.weekday, ScheduleSlot.start_time)
        )

        return list(result.scalars())

    async def _templates(self) -> list[SlotTemplate]:
        return [
            SlotTemplate(row.weekday, row.start_time, row.end_time, row.capacity, row.title, row.valid_from)
            for row in await self.get_slots()
        ]

    async def list_days_off(self, first_day: date, last_day: date) -> list[DayOff]:
        result = await self.session.execute(
            select(DayOff)
            .where(DayOff.workspace_id == self.ws, DayOff.day >= first_day, DayOff.day <= last_day)
            .order_by(DayOff.day)
        )

        return list(result.scalars())

    async def _lessons(self, first_day: date, last_day: date) -> list[Lesson]:
        result = await self.session.execute(
            select(Lesson).where(
                Lesson.workspace_id == self.ws,
                Lesson.start_at >= _day_start(first_day),
                Lesson.start_at < _day_start(last_day + timedelta(days=1)),
            )
        )

        return list(result.scalars())

    async def occurrences(self, first_day: date, last_day: date) -> list[Occurrence]:
        days_off = {row.day for row in await self.list_days_off(first_day, last_day)}
        lessons = [
            LessonInfo(
                row.id, row.start_at, row.end_at, row.capacity, row.title, row.source, row.cancelled
            )
            for row in await self._lessons(first_day, last_day)
        ]

        return build_occurrences(first_day, last_day, await self._templates(), days_off, lessons)

    async def _taken(self, lesson_ids: list[int]) -> dict[int, int]:
        if not lesson_ids:
            return {}

        result = await self.session.execute(
            select(Booking.lesson_id, func.count())
            .where(
                Booking.workspace_id == self.ws,
                Booking.lesson_id.in_(lesson_ids),
                Booking.status.in_(BLOCKING_STATUSES),
            )
            .group_by(Booking.lesson_id)
        )

        return {lesson_id: count for lesson_id, count in result.all()}

    async def public_availability(self, first_day: date, last_day: date) -> AvailabilityRead:
        now = local_now(settings.LOCAL_UTC_OFFSET_MINUTES)
        first_day = max(first_day, now.date())
        last_day = min(last_day, now.date() + timedelta(days=settings.BOOKING_HORIZON_DAYS))

        if last_day < first_day:
            return AvailabilityRead(days=[])

        await self.extend_enrollments()

        occurrences = await self.occurrences(first_day, last_day)
        taken = await self._taken([o.lesson_id for o in occurrences if o.lesson_id])

        days: dict[date, list[PublicSlot]] = {}

        for occurrence in occurrences:
            left = seats_left(occurrence.capacity, taken.get(occurrence.lesson_id, 0))

            if occurrence.cancelled or occurrence.start <= now or left == 0:
                continue

            days.setdefault(occurrence.start.date(), []).append(
                PublicSlot(
                    start=occurrence.start,
                    end=occurrence.end,
                    capacity=occurrence.capacity,
                    seats_left=left,
                    title=occurrence.title,
                )
            )

        return AvailabilityRead(
            days=[DayAvailability(date=day, slots=slots) for day, slots in sorted(days.items())]
        )

    async def staff_lessons(self, first_day: date, last_day: date) -> list[LessonRead]:
        await self.extend_enrollments()

        occurrences = await self.occurrences(first_day, last_day)
        lesson_ids = [o.lesson_id for o in occurrences if o.lesson_id]

        by_lesson: dict[int, list[BookingRead]] = {}

        if lesson_ids:
            result = await self.session.execute(
                select(Booking)
                .where(
                    Booking.workspace_id == self.ws,
                    Booking.lesson_id.in_(lesson_ids),
                    Booking.status.in_(BLOCKING_STATUSES),
                )
                .order_by(Booking.id)
            )

            for booking in result.scalars().unique():
                by_lesson.setdefault(booking.lesson_id, []).append(to_booking_read(booking, True))

        return [
            LessonRead(
                start=o.start,
                end=o.end,
                capacity=o.capacity,
                seats_left=seats_left(o.capacity, len(by_lesson.get(o.lesson_id, []))),
                title=o.title,
                source=o.source,
                cancelled=o.cancelled,
                bookings=by_lesson.get(o.lesson_id, []),
            )
            for o in occurrences
        ]

    # --- постоянное время ученика ---

    async def _enrollment_student(self, student_id: int) -> Student:
        student = await self.session.get(Student, student_id)

        if student is None or student.workspace_id != self.ws:
            raise _error(status.HTTP_404_NOT_FOUND, "Student not found")

        return student

    async def list_enrollments(self, student_id: int) -> list[EnrollmentRead]:
        await self._enrollment_student(student_id)

        rows = (
            await self.session.execute(
                select(Enrollment)
                .where(Enrollment.workspace_id == self.ws, Enrollment.student_id == student_id)
                .order_by(Enrollment.weekday, Enrollment.start_time)
            )
        ).scalars()

        ends = {(t.weekday, t.start): t.end for t in await self._templates()}

        return [
            EnrollmentRead(
                id=row.id,
                student_id=row.student_id,
                weekday=row.weekday,
                start=row.start_time.strftime("%H:%M"),
                until=row.until,
                end=(ends[(row.weekday, row.start_time)].strftime("%H:%M") if (row.weekday, row.start_time) in ends else None),
            )
            for row in rows
        ]

    async def create_enrollment(self, student_id: int, data: EnrollmentCreate) -> list[EnrollmentRead]:
        student = await self._enrollment_student(student_id)

        if student.archived:
            raise _error(status.HTTP_404_NOT_FOUND, "Student not found")

        start = data.start.replace(second=0, microsecond=0, tzinfo=None)

        if data.until is not None and data.until < local_now(settings.LOCAL_UTC_OFFSET_MINUTES).date():
            raise _error(status.HTTP_400_BAD_REQUEST, "Invalid period")

        if not any(t.weekday == data.weekday and t.start == start for t in await self._templates()):
            raise _error(status.HTTP_404_NOT_FOUND, "Lesson not found")

        self.session.add(
            Enrollment(
                workspace_id=self.ws,
                student_id=student_id,
                weekday=data.weekday,
                start_time=start,
                until=data.until,
            )
        )

        try:
            await self.session.commit()
        except IntegrityError:
            await self.session.rollback()
            raise _error(status.HTTP_409_CONFLICT, "Already fixed")

        await self.extend_enrollments()

        return await self.list_enrollments(student_id)

    async def delete_enrollment(self, enrollment_id: int) -> None:
        enrollment = await self.session.get(Enrollment, enrollment_id)

        if enrollment is None or enrollment.workspace_id != self.ws:
            raise _error(status.HTTP_404_NOT_FOUND, "Enrollment not found")

        now = local_now(settings.LOCAL_UTC_OFFSET_MINUTES)

        # Будущие неоплаченные занятия, созданные автоматически, снимаем. Прошедшие и оплаченные остаются.
        future = select(Lesson.id).where(Lesson.workspace_id == self.ws, Lesson.start_at > now)

        await self.session.execute(
            update(Booking)
            .where(
                Booking.workspace_id == self.ws,
                Booking.enrollment_id == enrollment.id,
                Booking.status == BookingStatus.CONFIRMED,
                Booking.paid.is_(False),
                Booking.lesson_id.in_(future),
            )
            .values(status=BookingStatus.CANCELLED)
        )

        await self.session.delete(enrollment)
        await self.session.commit()

    async def extend_enrollments(self) -> None:
        """Создать записи по постоянному времени на ближайшие недели.

        Если запись на это занятие у ученика уже была (в том числе отменённая учителем), заново её не создаём.
        Если занятие переполнено, отменено или пересекается с другим занятием ученика, пропускаем."""
        enrollments = list(
            (await self.session.execute(select(Enrollment).where(Enrollment.workspace_id == self.ws))).scalars()
        )

        if not enrollments:
            return

        # Один поток на пространство: два одновременных запроса не создадут дубли.
        await self.session.execute(select(func.pg_advisory_xact_lock(self.ws)))

        now = local_now(settings.LOCAL_UTC_OFFSET_MINUTES)
        occurrences = await self.occurrences(now.date(), now.date() + timedelta(days=ENROLLMENT_HORIZON_DAYS))

        student_ids = {e.student_id for e in enrollments}
        active = {
            sid
            for sid in (
                await self.session.execute(
                    select(Student.id).where(
                        Student.workspace_id == self.ws,
                        Student.id.in_(student_ids),
                        Student.archived.is_(False),
                    )
                )
            ).scalars()
        }

        wanted = [
            (e, o)
            for e in enrollments
            if e.student_id in active
            for o in occurrences
            if (e.until is None or o.start.date() <= e.until)
            and not o.cancelled
            and o.start > now
            and o.start.weekday() == e.weekday
            and o.start.time().replace(second=0, microsecond=0) == e.start_time
        ]

        if not wanted:
            return

        lesson_ids = [o.lesson_id for _, o in wanted if o.lesson_id]
        seen: set[tuple[int, int]] = set()

        if lesson_ids:
            seen = {
                (lesson_id, student_id)
                for lesson_id, student_id in (
                    await self.session.execute(
                        select(Booking.lesson_id, Booking.student_id).where(
                            Booking.workspace_id == self.ws,
                            Booking.lesson_id.in_(lesson_ids),
                            Booking.student_id.in_(student_ids),
                        )
                    )
                ).all()
            }

        todo = [(e, o) for e, o in wanted if not (o.lesson_id and (o.lesson_id, e.student_id) in seen)]

        if not todo:
            return

        workspace = await self.session.get(Workspace, self.ws)
        price = workspace.lesson_price if workspace else None
        created = False

        # Ученикам с абонементом записи ставятся только пока есть остаток занятий.
        room = await PaymentService(self.session, self.ws).package_room({e.student_id for e, _ in todo})

        for enrollment, occurrence in sorted(todo, key=lambda pair: pair[1].start):
            if enrollment.student_id in room and room[enrollment.student_id] <= 0:
                continue

            lesson = await self._materialize(occurrence)

            if lesson.cancelled:
                continue

            already = await self.session.scalar(
                select(func.count())
                .select_from(Booking)
                .where(Booking.lesson_id == lesson.id, Booking.student_id == enrollment.student_id)
            )

            if already or await self._count_blocking(lesson.id) >= lesson.capacity:
                continue

            clash = await self.session.scalar(
                select(func.count())
                .select_from(Booking)
                .join(Lesson, Booking.lesson_id == Lesson.id)
                .where(
                    Booking.workspace_id == self.ws,
                    Booking.student_id == enrollment.student_id,
                    Booking.status.in_(BLOCKING_STATUSES),
                    Lesson.start_at < lesson.end_at,
                    Lesson.end_at > lesson.start_at,
                )
            )

            if clash:
                continue

            self.session.add(
                Booking(
                    workspace_id=self.ws,
                    lesson_id=lesson.id,
                    student_id=enrollment.student_id,
                    booked_by_id=None,
                    status=BookingStatus.CONFIRMED,
                    price=price,
                    enrollment_id=enrollment.id,
                )
            )
            # Следующий проход видит эту запись при проверке пересечений.
            await self.session.flush()
            created = True

            if enrollment.student_id in room:
                room[enrollment.student_id] -= 1

        try:
            await self.session.commit()
        except IntegrityError:
            await self.session.rollback()
        else:
            if not created:
                await self.session.rollback()

    # --- шаблон недели ---

    async def replace_slots(self, items: list[SlotItem]) -> list[ScheduleSlot]:
        templates = [
            SlotTemplate(item.weekday, item.start, item.end, item.capacity, item.title)
            for item in items
        ]

        problem = validate_templates(templates)

        if problem:
            raise _error(status.HTTP_400_BAD_REQUEST, problem)

        # Неизменённые строки сохраняют свою дату начала, новые действуют с сегодняшнего дня.
        old = {(row.weekday, row.start_time, row.end_time): row.valid_from for row in await self.get_slots()}
        today = local_now(settings.LOCAL_UTC_OFFSET_MINUTES).date()

        await self.session.execute(delete(ScheduleSlot).where(ScheduleSlot.workspace_id == self.ws))

        for item in items:
            key = (item.weekday, item.start, item.end)

            self.session.add(
                ScheduleSlot(
                    workspace_id=self.ws,
                    weekday=item.weekday,
                    start_time=item.start,
                    end_time=item.end,
                    capacity=item.capacity,
                    title=item.title,
                    valid_from=old[key] if key in old else today,
                )
            )

        await self.session.commit()

        return await self.get_slots()

    # --- выходные дни ---

    async def add_day_off(self, day: date, note: str | None) -> DayOff:
        booked = await self.session.scalar(
            select(func.count())
            .select_from(Booking)
            .join(Lesson, Booking.lesson_id == Lesson.id)
            .where(
                Booking.workspace_id == self.ws,
                Lesson.start_at >= _day_start(day),
                Lesson.start_at < _day_start(day + timedelta(days=1)),
                Booking.status.in_(BLOCKING_STATUSES),
            )
        )

        if booked:
            raise _error(status.HTTP_409_CONFLICT, "Day has bookings")

        row = await self.session.get(DayOff, (self.ws, day))

        if row is None:
            row = DayOff(workspace_id=self.ws, day=day, note=note)
            self.session.add(row)
        else:
            row.note = note

        await self.session.commit()

        return row

    async def remove_day_off(self, day: date) -> None:
        await self.session.execute(delete(DayOff).where(DayOff.workspace_id == self.ws, DayOff.day == day))
        await self.session.commit()

    # --- занятия ---

    async def _occurrence_at(self, start: datetime) -> Occurrence | None:
        for occurrence in await self.occurrences(start.date(), start.date()):
            if occurrence.start == start:
                return occurrence

        return None

    async def _materialize(self, occurrence: Occurrence) -> Lesson:
        """Создать строку занятия, если её нет, и заблокировать её до конца транзакции."""
        await self.session.execute(
            pg_insert(Lesson)
            .values(
                workspace_id=self.ws,
                start_at=occurrence.start,
                end_at=occurrence.end,
                capacity=occurrence.capacity,
                title=occurrence.title,
                source=occurrence.source,
            )
            .on_conflict_do_nothing(index_elements=[Lesson.workspace_id, Lesson.start_at])
        )

        result = await self.session.execute(
            select(Lesson)
            .where(Lesson.workspace_id == self.ws, Lesson.start_at == occurrence.start)
            .with_for_update()
            .execution_options(populate_existing=True)
        )

        return result.scalar_one()

    async def ensure_lesson(self, start: datetime) -> Lesson:
        """Занятие по времени начала (создаёт строку в базе, если её ещё нет). Для отменённого ошибка."""
        occurrence = await self._occurrence_at(start)

        if occurrence is None:
            raise _error(status.HTTP_404_NOT_FOUND, "Lesson not found")

        lesson = await self._materialize(occurrence)

        if lesson.cancelled:
            raise _error(status.HTTP_409_CONFLICT, "Lesson cancelled")

        return lesson

    async def _count_blocking(self, lesson_id: int) -> int:
        return (
            await self.session.scalar(
                select(func.count())
                .select_from(Booking)
                .where(
                    Booking.workspace_id == self.ws,
                    Booking.lesson_id == lesson_id,
                    Booking.status.in_(BLOCKING_STATUSES),
                )
            )
            or 0
        )

    async def create_lesson(self, data: LessonCreate) -> LessonRead:
        if data.end <= data.start or data.end.date() != data.start.date():
            raise _error(status.HTTP_400_BAD_REQUEST, "Invalid slot")

        if data.capacity > MAX_CAPACITY:
            raise _error(status.HTTP_400_BAD_REQUEST, "Invalid slot")

        day = data.start.date()

        if await self.session.get(DayOff, (self.ws, day)):
            raise _error(status.HTTP_409_CONFLICT, "Day off")

        for other in await self.occurrences(day, day):
            if not other.cancelled and intervals_overlap(data.start, data.end, other.start, other.end):
                raise _error(status.HTTP_409_CONFLICT, "Slots overlap")

        self.session.add(
            Lesson(
                workspace_id=self.ws,
                start_at=data.start,
                end_at=data.end,
                capacity=data.capacity,
                title=data.title,
                source="manual",
            )
        )

        try:
            await self.session.commit()
        except IntegrityError:
            await self.session.rollback()
            raise _error(status.HTTP_409_CONFLICT, "Lesson already exists")

        return await self._lesson_read(data.start)

    async def _lesson_read(self, start: datetime) -> LessonRead:
        for lesson in await self.staff_lessons(start.date(), start.date()):
            if lesson.start == start:
                return lesson

        raise _error(status.HTTP_404_NOT_FOUND, "Lesson not found")

    async def patch_lesson(self, data: LessonPatch) -> LessonRead:
        occurrence = await self._occurrence_at(data.start)

        if occurrence is None:
            raise _error(status.HTTP_404_NOT_FOUND, "Lesson not found")

        lesson = await self._materialize(occurrence)

        if data.capacity is not None:
            if data.capacity < await self._count_blocking(lesson.id):
                raise _error(status.HTTP_409_CONFLICT, "Capacity below booked seats")

            lesson.capacity = data.capacity

        if data.title is not None:
            lesson.title = data.title or None

        if data.cancelled is True and not lesson.cancelled:
            lesson.cancelled = True

            # Отмена занятия освобождает все записи на него.
            await self.session.execute(
                update(Booking)
                .where(
                    Booking.workspace_id == self.ws,
                    Booking.lesson_id == lesson.id,
                    Booking.status.in_(BLOCKING_STATUSES),
                )
                .values(status=BookingStatus.CANCELLED)
            )
        elif data.cancelled is False:
            lesson.cancelled = False

        await self.session.commit()

        return await self._lesson_read(data.start)

    async def move_lesson(self, data: LessonMove) -> LessonRead:
        """Перенос занятия (форс-мажор): записи и домашние задания переезжают на новое время."""
        from app.models.learning import Homework

        if data.new_end <= data.new_start or data.new_end.date() != data.new_start.date():
            raise _error(status.HTTP_400_BAD_REQUEST, "Invalid slot")

        if data.new_start == data.start:
            raise _error(status.HTTP_400_BAD_REQUEST, "Invalid slot")

        occurrence = await self._occurrence_at(data.start)

        if occurrence is None or occurrence.cancelled:
            raise _error(status.HTTP_404_NOT_FOUND, "Lesson not found")

        day = data.new_start.date()

        if await self.session.get(DayOff, (self.ws, day)):
            raise _error(status.HTTP_409_CONFLICT, "Day off")

        for other in await self.occurrences(day, day):
            if other.start == occurrence.start or other.cancelled:
                continue

            if intervals_overlap(data.new_start, data.new_end, other.start, other.end):
                raise _error(status.HTTP_409_CONFLICT, "Slots overlap")

        original = await self._materialize(occurrence)

        moved = Lesson(
            workspace_id=self.ws,
            start_at=data.new_start,
            end_at=data.new_end,
            capacity=original.capacity,
            title=original.title,
            source="manual",
        )
        self.session.add(moved)

        try:
            await self.session.flush()
        except IntegrityError:
            await self.session.rollback()
            raise _error(status.HTTP_409_CONFLICT, "Lesson already exists")

        students = set(
            (
                await self.session.execute(
                    select(Booking.student_id).where(
                        Booking.workspace_id == self.ws,
                        Booking.lesson_id == original.id,
                        Booking.status.in_(BLOCKING_STATUSES),
                    )
                )
            ).scalars()
        )

        await self.session.execute(
            update(Booking)
            .where(
                Booking.workspace_id == self.ws,
                Booking.lesson_id == original.id,
                Booking.status.in_(BLOCKING_STATUSES),
            )
            .values(lesson_id=moved.id)
        )

        await self.session.execute(
            update(Homework)
            .where(Homework.workspace_id == self.ws, Homework.lesson_id == original.id)
            .values(lesson_id=moved.id)
        )

        original.cancelled = True

        payments = PaymentService(self.session, self.ws)

        for student_id in students:
            await payments.reallocate(student_id)

        await self.session.commit()

        return await self._lesson_read(data.new_start)

    # --- записи ---

    async def _parent_student_ids(self, user: User) -> set[int]:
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

    async def _load_booking(self, booking_id: int) -> Booking | None:
        result = await self.session.execute(
            select(Booking)
            .where(Booking.id == booking_id, Booking.workspace_id == self.ws)
            .execution_options(populate_existing=True)
        )

        return result.scalar_one_or_none()

    async def list_bookings(
        self,
        user: User,
        staff: bool,
        first_day: date,
        last_day: date,
    ) -> list[BookingRead]:
        await self.extend_enrollments()

        stmt = (
            select(Booking)
            .join(Lesson, Booking.lesson_id == Lesson.id)
            .where(
                Booking.workspace_id == self.ws,
                Lesson.start_at >= _day_start(first_day),
                Lesson.start_at < _day_start(last_day + timedelta(days=1)),
            )
            .order_by(Lesson.start_at, Booking.id)
        )

        if not staff:
            linked = await self._linked_student_ids(user)

            if not linked:
                return []

            stmt = stmt.where(Booking.student_id.in_(linked))

        result = await self.session.execute(stmt)
        full_access = None if staff else await self._parent_student_ids(user)

        return [
            to_booking_read(
                booking,
                staff,
                hide_money=full_access is not None and booking.student_id not in full_access,
            )
            for booking in result.scalars().unique()
        ]

    async def create_booking(self, user: User, staff: bool, data: BookingCreate) -> BookingRead:
        now = local_now(settings.LOCAL_UTC_OFFSET_MINUTES)

        if data.start <= now:
            raise _error(status.HTTP_400_BAD_REQUEST, "Lesson already started")

        if data.start.date() > now.date() + timedelta(days=settings.BOOKING_HORIZON_DAYS):
            raise _error(status.HTTP_400_BAD_REQUEST, "Too far ahead")

        student = await self.session.get(Student, data.student_id)

        if student is None or student.archived or student.workspace_id != self.ws:
            raise _error(status.HTTP_404_NOT_FOUND, "Student not found")

        if not staff:
            if student.id not in await self._linked_student_ids(user):
                raise _error(status.HTTP_403_FORBIDDEN, "Student is not linked")

            if student.id not in await self._parent_student_ids(user):
                raise _error(status.HTTP_403_FORBIDDEN, "Only a parent can do this")

            pending = await self.session.scalar(
                select(func.count())
                .select_from(Booking)
                .where(
                    Booking.workspace_id == self.ws,
                    Booking.booked_by_id == user.id,
                    Booking.status == BookingStatus.PENDING,
                )
            )

            if (pending or 0) >= MAX_PENDING_PER_PARENT:
                raise _error(status.HTTP_429_TOO_MANY_REQUESTS, "Too many pending bookings")

        occurrence = await self._occurrence_at(data.start)

        if occurrence is None:
            raise _error(status.HTTP_404_NOT_FOUND, "Lesson not found")

        if occurrence.cancelled:
            raise _error(status.HTTP_409_CONFLICT, "Lesson cancelled")

        lesson = await self._materialize(occurrence)

        if lesson.cancelled:
            raise _error(status.HTTP_409_CONFLICT, "Lesson cancelled")

        if await self._count_blocking(lesson.id) >= lesson.capacity:
            raise _error(status.HTTP_409_CONFLICT, "Lesson is full")

        clash = await self.session.scalar(
            select(func.count())
            .select_from(Booking)
            .join(Lesson, Booking.lesson_id == Lesson.id)
            .where(
                Booking.workspace_id == self.ws,
                Booking.student_id == student.id,
                Booking.status.in_(BLOCKING_STATUSES),
                Lesson.start_at < lesson.end_at,
                Lesson.end_at > lesson.start_at,
            )
        )

        if clash:
            raise _error(status.HTTP_409_CONFLICT, "Student already has a lesson at this time")

        workspace = await self.session.get(Workspace, self.ws)

        booking = Booking(
            workspace_id=self.ws,
            lesson_id=lesson.id,
            student_id=student.id,
            booked_by_id=user.id,
            # Записи сотрудника подтверждены сразу, записи родителя ждут подтверждения.
            status=BookingStatus.CONFIRMED if staff else BookingStatus.PENDING,
            note=data.note,
            price=workspace.lesson_price if workspace else None,
        )

        self.session.add(booking)

        try:
            await self.session.commit()
        except IntegrityError:
            await self.session.rollback()
            raise _error(status.HTTP_409_CONFLICT, "Already booked")

        loaded = await self._load_booking(booking.id)

        return to_booking_read(loaded, staff)

    async def update_payment(self, booking_id: int, data: PaymentUpdate) -> BookingRead:
        """Цена и отметка «оплачено»: только сотрудники (проверяет роутер)."""
        booking = await self._load_booking(booking_id)

        if booking is None:
            raise _error(status.HTTP_404_NOT_FOUND, "Booking not found")

        if data.price is not None:
            booking.price = data.price

        await self.session.flush()
        await PaymentService(self.session, self.ws).reallocate(booking.student_id)
        await self.session.commit()

        loaded = await self._load_booking(booking_id)

        return to_booking_read(loaded, True)

    async def change_status(
        self,
        user: User,
        staff: bool,
        booking_id: int,
        new_status: str,
    ) -> BookingRead:
        booking = await self._load_booking(booking_id)

        if booking is None or (
            not staff and booking.student_id not in await self._linked_student_ids(user)
        ):
            raise _error(status.HTTP_404_NOT_FOUND, "Booking not found")

        if not staff and booking.student_id not in await self._parent_student_ids(user):
            raise _error(status.HTTP_403_FORBIDDEN, "Only a parent can do this")

        now = local_now(settings.LOCAL_UTC_OFFSET_MINUTES)

        if not can_change_status(
            "staff" if staff else "parent",
            booking.status,
            new_status,
            booking.lesson.start_at,
            now,
        ):
            raise _error(status.HTTP_409_CONFLICT, "Status change not allowed")

        booking.status = new_status
        await self.session.flush()
        await PaymentService(self.session, self.ws).reallocate(booking.student_id)
        await self.session.commit()

        loaded = await self._load_booking(booking_id)

        return to_booking_read(loaded, staff)
