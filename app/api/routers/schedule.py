from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.context import Ctx, get_ctx
from app.api.dependencies.roles import require_staff
from app.database.session import get_db
from app.schemas.schedule import (
    AvailabilityRead,
    BookingCreate,
    BookingRead,
    BookingStatusUpdate,
    DayOffCreate,
    DayOffRead,
    EnrollmentCreate,
    EnrollmentRead,
    LessonCreate,
    LessonMove,
    LessonPatch,
    LessonRead,
    PackageCreate,
    PackageSummary,
    PaymentCreate,
    PaymentRead,
    PaymentUpdate,
    SlotRead,
    SlotsUpdate,
)
from app.services.payment_service import PaymentService
from app.services.schedule_service import MAX_RANGE_DAYS, ScheduleService
from app.services.workspace_service import WorkspaceService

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

@router.get("/public/{slug}/availability", response_model=AvailabilityRead)
async def public_availability(
    slug: str,
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    db: AsyncSession = Depends(get_db),
):
    _check_range(from_date, to_date)

    workspace = await WorkspaceService(db).by_slug(slug)

    if workspace is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")

    return await ScheduleService(db, workspace.id).public_availability(from_date, to_date)


# --- настройка расписания: учитель и помощник ---

@router.get("/schedule/slots", response_model=list[SlotRead])
async def get_slots(
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return _slots(await ScheduleService(db, ctx.workspace_id).get_slots())


@router.put("/schedule/slots", response_model=list[SlotRead])
async def put_slots(
    data: SlotsUpdate,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return _slots(await ScheduleService(db, ctx.workspace_id).replace_slots(data.items))


@router.get("/schedule/days-off", response_model=list[DayOffRead])
async def get_days_off(
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    _check_range(from_date, to_date)

    rows = await ScheduleService(db, ctx.workspace_id).list_days_off(from_date, to_date)

    return [DayOffRead(day=row.day, note=row.note) for row in rows]


@router.post("/schedule/days-off", response_model=DayOffRead, status_code=status.HTTP_201_CREATED)
async def add_day_off(
    data: DayOffCreate,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    row = await ScheduleService(db, ctx.workspace_id).add_day_off(data.day, data.note)

    return DayOffRead(day=row.day, note=row.note)


@router.delete("/schedule/days-off/{day}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_day_off(
    day: date,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    await ScheduleService(db, ctx.workspace_id).remove_day_off(day)


@router.get("/schedule/lessons", response_model=list[LessonRead])
async def get_lessons(
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    _check_range(from_date, to_date)

    return await ScheduleService(db, ctx.workspace_id).staff_lessons(from_date, to_date)


@router.post("/schedule/lessons", response_model=LessonRead, status_code=status.HTTP_201_CREATED)
async def create_lesson(
    data: LessonCreate,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return await ScheduleService(db, ctx.workspace_id).create_lesson(data)


@router.post("/schedule/lessons/move", response_model=LessonRead)
async def move_lesson(
    data: LessonMove,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return await ScheduleService(db, ctx.workspace_id).move_lesson(data)


@router.patch("/schedule/lessons", response_model=LessonRead)
async def patch_lesson(
    data: LessonPatch,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return await ScheduleService(db, ctx.workspace_id).patch_lesson(data)


# --- записи на занятия ---

@router.get("/bookings", response_model=list[BookingRead])
async def list_bookings(
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    ctx: Ctx = Depends(get_ctx),
    db: AsyncSession = Depends(get_db),
):
    """Сотрудники видят все записи, родитель только записи своих детей."""
    _check_range(from_date, to_date)

    return await ScheduleService(db, ctx.workspace_id).list_bookings(ctx.user, ctx.is_staff, from_date, to_date)


@router.post("/bookings", response_model=BookingRead, status_code=status.HTTP_201_CREATED)
async def create_booking(
    data: BookingCreate,
    ctx: Ctx = Depends(get_ctx),
    db: AsyncSession = Depends(get_db),
):
    return await ScheduleService(db, ctx.workspace_id).create_booking(ctx.user, ctx.is_staff, data)


@router.patch("/bookings/{booking_id}/status", response_model=BookingRead)
async def update_booking_status(
    booking_id: int,
    data: BookingStatusUpdate,
    ctx: Ctx = Depends(get_ctx),
    db: AsyncSession = Depends(get_db),
):
    return await ScheduleService(db, ctx.workspace_id).change_status(ctx.user, ctx.is_staff, booking_id, data.status)


@router.patch("/bookings/{booking_id}/payment", response_model=BookingRead)
async def update_booking_payment(
    booking_id: int,
    data: PaymentUpdate,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    """Цена и отметка «оплачено»: ставит учитель или помощник."""
    return await ScheduleService(db, ctx.workspace_id).update_payment(booking_id, data)


# --- постоянное время ученика: каждую неделю в этот день и час ---

@router.get("/students/{student_id}/enrollments", response_model=list[EnrollmentRead])
async def list_enrollments(
    student_id: int,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return await ScheduleService(db, ctx.workspace_id).list_enrollments(student_id)


@router.post(
    "/students/{student_id}/enrollments",
    response_model=list[EnrollmentRead],
    status_code=status.HTTP_201_CREATED,
)
async def create_enrollment(
    student_id: int,
    data: EnrollmentCreate,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    """Закрепить время за учеником: записи создаются на ближайшие недели и потом продлеваются сами."""
    return await ScheduleService(db, ctx.workspace_id).create_enrollment(student_id, data)


@router.delete("/enrollments/{enrollment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_enrollment(
    enrollment_id: int,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    await ScheduleService(db, ctx.workspace_id).delete_enrollment(enrollment_id)


# --- оплаты: учитель вносит деньги, занятия закрываются по порядку ---

@router.post(
    "/students/{student_id}/payments",
    response_model=PaymentRead,
    status_code=status.HTTP_201_CREATED,
)
async def add_payment(
    student_id: int,
    data: PaymentCreate,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return await PaymentService(db, ctx.workspace_id).add(student_id, data)


@router.delete("/payments/{payment_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_payment(
    payment_id: int,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    await PaymentService(db, ctx.workspace_id).delete(payment_id)


# --- абонементы: N занятий, остаток считается автоматически ---

@router.post(
    "/students/{student_id}/packages",
    response_model=PackageSummary,
    status_code=status.HTTP_201_CREATED,
)
async def add_package(
    student_id: int,
    data: PackageCreate,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    summary = await PaymentService(db, ctx.workspace_id).add_package(student_id, data)
    # Постоянное время ученика сразу заполняется занятиями по новому абонементу.
    await ScheduleService(db, ctx.workspace_id).extend_enrollments()

    return await PaymentService(db, ctx.workspace_id).package_summary(student_id) or summary


@router.delete("/packages/{package_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_package(
    package_id: int,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    await PaymentService(db, ctx.workspace_id).delete_package(package_id)
