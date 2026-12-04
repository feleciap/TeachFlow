from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.roles import require_role, require_staff
from app.database.session import get_db
from app.models.user import User, UserRole
from app.schemas.learning import (
    DoneUpdate,
    HomeworkCreate,
    HomeworkParentRead,
    HomeworkStaffRead,
    HomeworkUpdate,
    MessageCreate,
    MessageRead,
)
from app.services.learning_service import LearningService
from app.services.schedule_service import MAX_RANGE_DAYS

router = APIRouter(tags=["Learning"])


def _check_range(first_day: date, last_day: date) -> None:
    if last_day < first_day or (last_day - first_day).days > MAX_RANGE_DAYS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid date range",
        )


# --- домашние задания: учитель и помощник ---

@router.get("/homework", response_model=list[HomeworkStaffRead])
async def list_homework(
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    _: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    _check_range(from_date, to_date)

    return await LearningService(db).list_staff(from_date, to_date)


@router.post("/homework", response_model=HomeworkStaffRead, status_code=status.HTTP_201_CREATED)
async def create_homework(
    data: HomeworkCreate,
    staff: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return await LearningService(db).create(staff, data)


@router.patch("/homework/{homework_id}", response_model=HomeworkStaffRead)
async def update_homework(
    homework_id: int,
    data: HomeworkUpdate,
    _: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return await LearningService(db).update(homework_id, data)


@router.delete("/homework/{homework_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_homework(
    homework_id: int,
    _: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    await LearningService(db).delete(homework_id)


# --- домашние задания: родитель ---

@router.get("/my/homework", response_model=list[HomeworkParentRead])
async def my_homework(
    from_date: date = Query(alias="from"),
    to_date: date = Query(alias="to"),
    parent: User = Depends(require_role(UserRole.PARENT)),
    db: AsyncSession = Depends(get_db),
):
    _check_range(from_date, to_date)

    return await LearningService(db).list_parent(parent, from_date, to_date)


@router.put("/my/homework/{homework_id}/done", status_code=status.HTTP_204_NO_CONTENT)
async def mark_homework_done(
    homework_id: int,
    data: DoneUpdate,
    parent: User = Depends(require_role(UserRole.PARENT)),
    db: AsyncSession = Depends(get_db),
):
    await LearningService(db).set_done(parent, homework_id, data.student_id, data.done)


# --- переписка по ученику: сотрудники и привязанные родители ---

@router.get("/students/{student_id}/messages", response_model=list[MessageRead])
async def list_messages(
    student_id: int,
    before_id: int | None = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await LearningService(db).list_messages(user, student_id, before_id)


@router.post(
    "/students/{student_id}/messages",
    response_model=MessageRead,
    status_code=status.HTTP_201_CREATED,
)
async def post_message(
    student_id: int,
    data: MessageCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    return await LearningService(db).post_message(user, student_id, data.text)


@router.delete("/messages/{message_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_message(
    message_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await LearningService(db).delete_message(user, message_id)
