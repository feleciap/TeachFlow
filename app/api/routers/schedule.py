from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.roles import require_staff
from app.database.session import get_db
from app.models.user import User
from app.schemas.schedule import (
    AvailabilityRead,
    BookingCreate,
    BookingRead,
    BookingStatusUpdate,
    DayOffCreate,
    DayOffRead,
    LessonCreate,
    LessonPatch,
    LessonRead,
    SlotRead,
    SlotsUpdate,
)
from app.services.schedule_service import MAX_RANGE_DAYS, ScheduleService

router = APIRouter(tags=["Schedule"])


def _check_range(first_day: date, last_day: date) -> None:
    if last_day < first_day or (last_day - first_day).days > MAX_RANGE_DAYS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid date range",
        )


def _slots(rows) -> list[SlotRead]:
    return [
        SlotRead(
            weekday=row.weekday,
            start=row.start_time.strftime("%H:%M"),
            end=row.end_time.strftime("%H:%M"),
            capacity=row.capacity,
            title=row.title,
        )
        for row in rows
    ]


# --- публично, без входа: гость видит только свободные места ---

@router.get("/public/availability", response_model=AvailabilityRead)
async def public_availability(
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    db: AsyncSession = Depends(get_db),
):
    _check_range(from_date, to_date)

    return await ScheduleService(db).public_availability(from_date, to_date)


# --- настройка расписания: учитель и помощник ---

@router.get("/schedule/slots", response_model=list[SlotRead])
async def get_slots(
    _: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return _slots(await ScheduleService(db).get_slots())


@router.put("/schedule/slots", response_model=list[SlotRead])
async def put_slots(
    data: SlotsUpdate,
    _: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return _slots(await ScheduleService(db).replace_slots(data.items))


@router.get("/schedule/days-off", response_model=list[DayOffRead])
async def get_days_off(
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    _: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    _check_range(from_date, to_date)

    rows = await ScheduleService(db).list_days_off(from_date, to_date)

    return [DayOffRead(day=row.day, note=row.note) for row in rows]


@router.post("/schedule/days-off", response_model=DayOffRead, status_code=status.HTTP_201_CREATED)
async def add_day_off(
    data: DayOffCreate,
    _: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    row = await ScheduleService(db).add_day_off(data.day, data.note)

    return DayOffRead(day=row.day, note=row.note)


@router.delete("/schedule/days-off/{day}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_day_off(
    day: date,
    _: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    await ScheduleService(db).remove_day_off(day)


@router.get("/schedule/lessons", response_model=list[LessonRead])
async def get_lessons(
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    _: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    _check_range(from_date, to_date)

    return await ScheduleService(db).staff_lessons(from_date, to_date)


@router.post("/schedule/lessons", response_model=LessonRead, status_code=status.HTTP_201_CREATED)
async def create_lesson(
    data: LessonCreate,
    _: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return await ScheduleService(db).create_lesson(data)


@router.patch("/schedule/lessons", response_model=LessonRead)
async def patch_lesson(
    data: LessonPatch,
    _: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return await ScheduleService(db).patch_lesson(data)


# --- записи на занятия ---

@router.get("/bookings", response_model=list[BookingRead])
async def list_bookings(
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Сотрудники видят все записи, родитель только записи своих детей."""
    _check_range(from_date, to_date)

    return await ScheduleService(db).list_bookings(user, from_date, to_date)


@router.post("/bookings", response_model=BookingRead, status_code=status.HTTP_201_CREATED)
async def create_booking(
    data: BookingCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await ScheduleService(db).create_booking(user, data)


@router.patch("/bookings/{booking_id}/status", response_model=BookingRead)
async def update_booking_status(
    booking_id: int,
    data: BookingStatusUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await ScheduleService(db).change_status(user, booking_id, data.status)
