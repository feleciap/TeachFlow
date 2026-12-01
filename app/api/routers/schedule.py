from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.roles import require_role
from app.core.config import settings
from app.database.session import get_db
from app.models.user import User, UserRole
from app.schemas.schedule import (
    AvailabilityRead,
    BookingCreate,
    BookingRead,
    BookingStatusUpdate,
    DayAvailability,
    WorkingHoursRead,
    WorkingHoursResponse,
    WorkingHoursUpdate,
)
from app.services.schedule_service import (
    MAX_RANGE_DAYS,
    ScheduleService,
    to_booking_read,
)


router = APIRouter(tags=["Schedule"])


def _check_range(first_day: date, last_day: date) -> None:
    if last_day < first_day or (last_day - first_day).days > MAX_RANGE_DAYS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid date range",
        )


def _hours_response(rows) -> WorkingHoursResponse:
    return WorkingHoursResponse(
        lesson_minutes=settings.LESSON_MINUTES,
        items=[
            WorkingHoursRead(
                weekday=row.weekday,
                start=row.start_time.strftime("%H:%M"),
                end=row.end_time.strftime("%H:%M"),
            )
            for row in rows
        ],
    )


# --- публично, без входа: гость видит только свободное время ---

@router.get("/public/availability", response_model=AvailabilityRead)
async def public_availability(
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    db: AsyncSession = Depends(get_db),
):
    _check_range(from_date, to_date)

    free = await ScheduleService(db).free_slots(from_date, to_date)

    return AvailabilityRead(
        lesson_minutes=settings.LESSON_MINUTES,
        days=[
            DayAvailability(
                date=day,
                slots=[slot.strftime("%H:%M") for slot in slots],
            )
            for day, slots in sorted(free.items())
        ],
    )


# --- рабочие часы учителя ---

@router.get("/schedule/working-hours", response_model=WorkingHoursResponse)
async def get_working_hours(
    teacher: User = Depends(require_role(UserRole.TEACHER)),
    db: AsyncSession = Depends(get_db),
):
    return _hours_response(await ScheduleService(db).get_working_hours(teacher.id))


@router.put("/schedule/working-hours", response_model=WorkingHoursResponse)
async def put_working_hours(
    data: WorkingHoursUpdate,
    teacher: User = Depends(require_role(UserRole.TEACHER)),
    db: AsyncSession = Depends(get_db),
):
    rows = await ScheduleService(db).replace_working_hours(teacher.id, data.items)

    return _hours_response(rows)


# --- записи на занятия ---

@router.get("/bookings", response_model=list[BookingRead])
async def list_bookings(
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Учитель видит все свои занятия, клиент только свои."""
    bookings = await ScheduleService(db).list_bookings(user, from_date, to_date)

    is_teacher = user.role == UserRole.TEACHER.value

    return [to_booking_read(booking, is_teacher) for booking in bookings]


@router.post(
    "/bookings",
    response_model=BookingRead,
    status_code=status.HTTP_201_CREATED,
)
async def create_booking(
    data: BookingCreate,
    client: User = Depends(require_role(UserRole.PARENT, UserRole.STUDENT)),
    db: AsyncSession = Depends(get_db),
):
    booking = await ScheduleService(db).create_booking(client, data)

    return to_booking_read(booking, for_teacher=False)


@router.patch("/bookings/{booking_id}/status", response_model=BookingRead)
async def update_booking_status(
    booking_id: int,
    data: BookingStatusUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    booking = await ScheduleService(db).change_status(user, booking_id, data.status)

    return to_booking_read(booking, user.role == UserRole.TEACHER.value)
