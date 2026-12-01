from datetime import date, datetime, time, timedelta

from fastapi import HTTPException, status
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.booking import BLOCKING_STATUSES, Booking, BookingStatus
from app.models.child import Child
from app.models.user import User, UserRole
from app.models.working_hours import WorkingHours
from app.schemas.schedule import (
    BookingCreate,
    BookingRead,
    WorkingHoursItem,
)
from app.services.slots import (
    can_change_status,
    free_slots_for_range,
    local_now,
    windows_overlap,
)

MAX_RANGE_DAYS = 93
MAX_PENDING_PER_CLIENT = 5


def _error(code: int, detail: str) -> HTTPException:
    return HTTPException(status_code=code, detail=detail)


def display_name(user: User) -> str:
    full_name = " ".join(part for part in (user.first_name, user.last_name) if part)

    if full_name:
        return full_name

    if user.username:
        return f"@{user.username}"

    return user.email or f"Клиент {user.id}"


def contact_of(user: User) -> str | None:
    if user.username:
        return f"@{user.username}"

    return user.email


def to_booking_read(booking: Booking, for_teacher: bool) -> BookingRead:
    return BookingRead(
        id=booking.id,
        start=booking.start_at,
        end=booking.end_at,
        status=BookingStatus(booking.status),
        note=booking.client_note,
        client_name=display_name(booking.client),
        client_contact=contact_of(booking.client) if for_teacher else None,
        child_id=booking.child_id,
        child_name=booking.child.first_name if booking.child else None,
    )


class ScheduleService:
    def __init__(self, db: AsyncSession):
        self.db = db

    def now(self) -> datetime:
        return local_now(settings.LOCAL_UTC_OFFSET_MINUTES)

    # --- учитель ---

    async def get_teacher(self) -> User | None:
        """Единственный учитель платформы: первый зарегистрированный с ролью учителя."""
        result = await self.db.execute(
            select(User)
            .where(User.role == UserRole.TEACHER.value)
            .order_by(User.id)
            .limit(1)
        )

        return result.scalar_one_or_none()

    async def get_working_hours(self, teacher_id: int) -> list[WorkingHours]:
        result = await self.db.execute(
            select(WorkingHours)
            .where(WorkingHours.teacher_id == teacher_id)
            .order_by(WorkingHours.weekday, WorkingHours.start_time)
        )

        return list(result.scalars().all())

    async def replace_working_hours(
        self,
        teacher_id: int,
        items: list[WorkingHoursItem],
    ) -> list[WorkingHours]:
        by_weekday: dict[int, list[tuple[time, time]]] = {}

        for item in items:
            if item.start >= item.end:
                raise _error(status.HTTP_400_BAD_REQUEST, "Invalid working hours")

            by_weekday.setdefault(item.weekday, []).append((item.start, item.end))

        if any(windows_overlap(windows) for windows in by_weekday.values()):
            raise _error(status.HTTP_400_BAD_REQUEST, "Working hours overlap")

        await self.db.execute(
            delete(WorkingHours).where(WorkingHours.teacher_id == teacher_id)
        )

        self.db.add_all(
            WorkingHours(
                teacher_id=teacher_id,
                weekday=item.weekday,
                start_time=item.start,
                end_time=item.end,
            )
            for item in items
        )

        await self.db.commit()

        return await self.get_working_hours(teacher_id)

    # --- свободное время ---

    async def free_slots(
        self,
        first_day: date,
        last_day: date,
    ) -> dict[date, list[datetime]]:
        teacher = await self.get_teacher()

        if teacher is None:
            return {}

        now = self.now()

        # Не показываем прошлое и то, что дальше горизонта записи.
        first_day = max(first_day, now.date())
        last_day = min(last_day, now.date() + timedelta(days=settings.BOOKING_HORIZON_DAYS))

        if first_day > last_day:
            return {}

        windows: dict[int, list[tuple[time, time]]] = {}

        for row in await self.get_working_hours(teacher.id):
            windows.setdefault(row.weekday, []).append((row.start_time, row.end_time))

        busy_result = await self.db.execute(
            select(Booking.start_at).where(
                Booking.teacher_id == teacher.id,
                Booking.status.in_(BLOCKING_STATUSES),
                Booking.start_at >= datetime.combine(first_day, time.min),
                Booking.start_at < datetime.combine(last_day + timedelta(days=1), time.min),
            )
        )

        return free_slots_for_range(
            first_day,
            last_day,
            windows,
            settings.LESSON_MINUTES,
            set(busy_result.scalars().all()),
            now,
        )

    # --- записи ---

    async def _load_booking(self, booking_id: int) -> Booking | None:
        result = await self.db.execute(
            select(Booking)
            .where(Booking.id == booking_id)
            .execution_options(populate_existing=True)
        )

        return result.unique().scalar_one_or_none()

    async def create_booking(self, client: User, data: BookingCreate) -> Booking:
        teacher = await self.get_teacher()

        if teacher is None:
            raise _error(status.HTTP_404_NOT_FOUND, "Teacher not found")

        child_id: int | None = None

        if client.role == UserRole.PARENT.value:
            if data.child_id is None:
                raise _error(status.HTTP_400_BAD_REQUEST, "Child is required")

            child = await self.db.get(Child, data.child_id)

            if child is None or child.parent_id != client.id:
                raise _error(status.HTTP_404_NOT_FOUND, "Child not found")

            child_id = child.id
        elif data.child_id is not None:
            raise _error(status.HTTP_400_BAD_REQUEST, "Child is not allowed")

        if data.start.tzinfo is not None:
            raise _error(status.HTTP_400_BAD_REQUEST, "Time is not available")

        start = data.start.replace(second=0, microsecond=0)

        free = await self.free_slots(start.date(), start.date())

        if start not in free.get(start.date(), []):
            raise _error(status.HTTP_400_BAD_REQUEST, "Time is not available")

        pending_count = await self.db.scalar(
            select(func.count())
            .select_from(Booking)
            .where(
                Booking.client_id == client.id,
                Booking.status == BookingStatus.PENDING.value,
            )
        )

        if (pending_count or 0) >= MAX_PENDING_PER_CLIENT:
            raise _error(status.HTTP_409_CONFLICT, "Too many pending bookings")

        booking = Booking(
            teacher_id=teacher.id,
            client_id=client.id,
            child_id=child_id,
            start_at=start,
            end_at=start + timedelta(minutes=settings.LESSON_MINUTES),
            status=BookingStatus.PENDING.value,
            client_note=(data.note or "").strip() or None,
        )

        self.db.add(booking)

        try:
            await self.db.commit()
        except IntegrityError:
            await self.db.rollback()
            raise _error(status.HTTP_409_CONFLICT, "Slot is already taken")

        return await self._load_booking(booking.id)

    async def list_bookings(
        self,
        user: User,
        first_day: date,
        last_day: date,
    ) -> list[Booking]:
        if last_day < first_day or (last_day - first_day).days > MAX_RANGE_DAYS:
            raise _error(status.HTTP_400_BAD_REQUEST, "Invalid date range")

        owner_column = (
            Booking.teacher_id
            if user.role == UserRole.TEACHER.value
            else Booking.client_id
        )

        result = await self.db.execute(
            select(Booking)
            .where(
                owner_column == user.id,
                Booking.start_at >= datetime.combine(first_day, time.min),
                Booking.start_at < datetime.combine(last_day + timedelta(days=1), time.min),
            )
            .order_by(Booking.start_at)
        )

        return list(result.unique().scalars().all())

    async def change_status(
        self,
        user: User,
        booking_id: int,
        new_status: BookingStatus,
    ) -> Booking:
        booking = await self._load_booking(booking_id)

        is_teacher = user.role == UserRole.TEACHER.value

        # Чужую запись не раскрываем: для всех она выглядит как несуществующая.
        if booking is None:
            raise _error(status.HTTP_404_NOT_FOUND, "Booking not found")

        owner_id = booking.teacher_id if is_teacher else booking.client_id

        if owner_id != user.id:
            raise _error(status.HTTP_404_NOT_FOUND, "Booking not found")

        if not can_change_status(
            "teacher" if is_teacher else "client",
            booking.status,
            new_status.value,
            booking.start_at,
            self.now(),
        ):
            raise _error(status.HTTP_409_CONFLICT, "Invalid status change")

        booking.status = new_status.value

        await self.db.commit()

        return await self._load_booking(booking_id)
