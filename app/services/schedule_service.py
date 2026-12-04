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
    Lesson,
    ScheduleSlot,
)
from app.models.student import LinkStatus, ParentLink, Student
from app.models.user import STAFF_ROLES, User
from app.schemas.people import StudentBrief
from app.schemas.schedule import (
    AvailabilityRead,
    BookingCreate,
    BookingRead,
    DayAvailability,
    LessonCreate,
    LessonPatch,
    LessonRead,
    PublicSlot,
    SlotItem,
)
from app.services.naming import display_name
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


def _error(code: int, detail: str) -> HTTPException:
    return HTTPException(status_code=code, detail=detail)


def is_staff(user: User) -> bool:
    return user.role in STAFF_ROLES


def _day_start(day: date) -> datetime:
    return datetime.combine(day, time.min)


def to_booking_read(booking: Booking, for_staff: bool) -> BookingRead:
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
    )


class ScheduleService:
    def __init__(self, session: AsyncSession):
        self.session = session

    # --- чтение расписания ---

    async def get_slots(self) -> list[ScheduleSlot]:
        result = await self.session.execute(
            select(ScheduleSlot).order_by(ScheduleSlot.weekday, ScheduleSlot.start_time)
        )

        return list(result.scalars())

    async def _templates(self) -> list[SlotTemplate]:
        return [
            SlotTemplate(row.weekday, row.start_time, row.end_time, row.capacity, row.title)
            for row in await self.get_slots()
        ]

    async def list_days_off(self, first_day: date, last_day: date) -> list[DayOff]:
        result = await self.session.execute(
            select(DayOff).where(DayOff.day >= first_day, DayOff.day <= last_day).order_by(DayOff.day)
        )

        return list(result.scalars())

    async def _lessons(self, first_day: date, last_day: date) -> list[Lesson]:
        result = await self.session.execute(
            select(Lesson).where(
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
            .where(Booking.lesson_id.in_(lesson_ids), Booking.status.in_(BLOCKING_STATUSES))
            .group_by(Booking.lesson_id)
        )

        return {lesson_id: count for lesson_id, count in result.all()}

    async def public_availability(self, first_day: date, last_day: date) -> AvailabilityRead:
        now = local_now(settings.LOCAL_UTC_OFFSET_MINUTES)
        first_day = max(first_day, now.date())
        last_day = min(last_day, now.date() + timedelta(days=settings.BOOKING_HORIZON_DAYS))

        if last_day < first_day:
            return AvailabilityRead(days=[])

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
        occurrences = await self.occurrences(first_day, last_day)
        lesson_ids = [o.lesson_id for o in occurrences if o.lesson_id]

        by_lesson: dict[int, list[BookingRead]] = {}

        if lesson_ids:
            result = await self.session.execute(
                select(Booking)
                .where(Booking.lesson_id.in_(lesson_ids), Booking.status.in_(BLOCKING_STATUSES))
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

    # --- шаблон недели ---

    async def replace_slots(self, items: list[SlotItem]) -> list[ScheduleSlot]:
        templates = [
            SlotTemplate(item.weekday, item.start, item.end, item.capacity, item.title)
            for item in items
        ]

        problem = validate_templates(templates)

        if problem:
            raise _error(status.HTTP_400_BAD_REQUEST, problem)

        await self.session.execute(delete(ScheduleSlot))

        for item in items:
            self.session.add(
                ScheduleSlot(
                    weekday=item.weekday,
                    start_time=item.start,
                    end_time=item.end,
                    capacity=item.capacity,
                    title=item.title,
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
                Lesson.start_at >= _day_start(day),
                Lesson.start_at < _day_start(day + timedelta(days=1)),
                Booking.status.in_(BLOCKING_STATUSES),
            )
        )

        if booked:
            raise _error(status.HTTP_409_CONFLICT, "Day has bookings")

        row = await self.session.get(DayOff, day)

        if row is None:
            row = DayOff(day=day, note=note)
            self.session.add(row)
        else:
            row.note = note

        await self.session.commit()

        return row

    async def remove_day_off(self, day: date) -> None:
        await self.session.execute(delete(DayOff).where(DayOff.day == day))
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
                start_at=occurrence.start,
                end_at=occurrence.end,
                capacity=occurrence.capacity,
                title=occurrence.title,
                source=occurrence.source,
            )
            .on_conflict_do_nothing(index_elements=[Lesson.start_at])
        )

        result = await self.session.execute(
            select(Lesson)
            .where(Lesson.start_at == occurrence.start)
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
                .where(Booking.lesson_id == lesson_id, Booking.status.in_(BLOCKING_STATUSES))
            )
            or 0
        )

    async def create_lesson(self, data: LessonCreate) -> LessonRead:
        if data.end <= data.start or data.end.date() != data.start.date():
            raise _error(status.HTTP_400_BAD_REQUEST, "Invalid slot")

        if data.capacity > MAX_CAPACITY:
            raise _error(status.HTTP_400_BAD_REQUEST, "Invalid slot")

        day = data.start.date()

        if await self.session.get(DayOff, day):
            raise _error(status.HTTP_409_CONFLICT, "Day off")

        for other in await self.occurrences(day, day):
            if not other.cancelled and intervals_overlap(data.start, data.end, other.start, other.end):
                raise _error(status.HTTP_409_CONFLICT, "Slots overlap")

        self.session.add(
            Lesson(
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
                .where(Booking.lesson_id == lesson.id, Booking.status.in_(BLOCKING_STATUSES))
                .values(status=BookingStatus.CANCELLED)
            )
        elif data.cancelled is False:
            lesson.cancelled = False

        await self.session.commit()

        return await self._lesson_read(data.start)

    # --- записи ---

    async def _linked_student_ids(self, parent: User) -> set[int]:
        result = await self.session.execute(
            select(ParentLink.student_id).where(
                ParentLink.parent_id == parent.id,
                ParentLink.status == LinkStatus.APPROVED.value,
                ParentLink.student_id.is_not(None),
            )
        )

        return set(result.scalars())

    async def _load_booking(self, booking_id: int) -> Booking | None:
        result = await self.session.execute(
            select(Booking).where(Booking.id == booking_id).execution_options(populate_existing=True)
        )

        return result.scalar_one_or_none()

    async def list_bookings(self, user: User, first_day: date, last_day: date) -> list[BookingRead]:
        stmt = (
            select(Booking)
            .join(Lesson, Booking.lesson_id == Lesson.id)
            .where(
                Lesson.start_at >= _day_start(first_day),
                Lesson.start_at < _day_start(last_day + timedelta(days=1)),
            )
            .order_by(Lesson.start_at, Booking.id)
        )

        staff = is_staff(user)

        if not staff:
            linked = await self._linked_student_ids(user)

            if not linked:
                return []

            stmt = stmt.where(Booking.student_id.in_(linked))

        result = await self.session.execute(stmt)

        return [to_booking_read(booking, staff) for booking in result.scalars().unique()]

    async def create_booking(self, user: User, data: BookingCreate) -> BookingRead:
        now = local_now(settings.LOCAL_UTC_OFFSET_MINUTES)
        staff = is_staff(user)

        if data.start <= now:
            raise _error(status.HTTP_400_BAD_REQUEST, "Lesson already started")

        if data.start.date() > now.date() + timedelta(days=settings.BOOKING_HORIZON_DAYS):
            raise _error(status.HTTP_400_BAD_REQUEST, "Too far ahead")

        student = await self.session.get(Student, data.student_id)

        if student is None or student.archived:
            raise _error(status.HTTP_404_NOT_FOUND, "Student not found")

        if not staff:
            if student.id not in await self._linked_student_ids(user):
                raise _error(status.HTTP_403_FORBIDDEN, "Student is not linked")

            pending = await self.session.scalar(
                select(func.count())
                .select_from(Booking)
                .where(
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
                Booking.student_id == student.id,
                Booking.status.in_(BLOCKING_STATUSES),
                Lesson.start_at < lesson.end_at,
                Lesson.end_at > lesson.start_at,
            )
        )

        if clash:
            raise _error(status.HTTP_409_CONFLICT, "Student already has a lesson at this time")

        booking = Booking(
            lesson_id=lesson.id,
            student_id=student.id,
            booked_by_id=user.id,
            # Записи сотрудника подтверждены сразу, записи родителя ждут подтверждения.
            status=BookingStatus.CONFIRMED if staff else BookingStatus.PENDING,
            note=data.note,
        )

        self.session.add(booking)

        try:
            await self.session.commit()
        except IntegrityError:
            await self.session.rollback()
            raise _error(status.HTTP_409_CONFLICT, "Already booked")

        loaded = await self._load_booking(booking.id)

        return to_booking_read(loaded, staff)

    async def change_status(self, user: User, booking_id: int, new_status: str) -> BookingRead:
        booking = await self._load_booking(booking_id)
        staff = is_staff(user)

        if booking is None or (
            not staff and booking.student_id not in await self._linked_student_ids(user)
        ):
            raise _error(status.HTTP_404_NOT_FOUND, "Booking not found")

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
        await self.session.commit()

        loaded = await self._load_booking(booking_id)

        return to_booking_read(loaded, staff)
