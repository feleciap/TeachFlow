from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.roles import require_role
from app.database.session import get_db
from app.models.booking import Booking
from app.models.child import Child
from app.models.user import User, UserRole
from app.schemas.schedule import ChildCreate, ChildRead, ChildUpdate


router = APIRouter(
    prefix="/children",
    tags=["Children"],
)

parent_only = require_role(UserRole.PARENT)


async def _get_own_child(db: AsyncSession, parent: User, child_id: int) -> Child:
    child = await db.get(Child, child_id)

    # Чужого ребёнка не раскрываем: для остальных он выглядит как несуществующий.
    if child is None or child.parent_id != parent.id:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Child not found",
        )

    return child


@router.get("", response_model=list[ChildRead])
async def list_children(
    parent: User = Depends(parent_only),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Child).where(Child.parent_id == parent.id).order_by(Child.id)
    )

    return result.scalars().all()


@router.post("", response_model=ChildRead, status_code=status.HTTP_201_CREATED)
async def create_child(
    data: ChildCreate,
    parent: User = Depends(parent_only),
    db: AsyncSession = Depends(get_db),
):
    child = Child(
        parent_id=parent.id,
        first_name=data.first_name.strip(),
        birth_year=data.birth_year,
        note=(data.note or "").strip() or None,
    )

    db.add(child)
    await db.commit()
    await db.refresh(child)

    return child


@router.patch("/{child_id}", response_model=ChildRead)
async def update_child(
    child_id: int,
    data: ChildUpdate,
    parent: User = Depends(parent_only),
    db: AsyncSession = Depends(get_db),
):
    child = await _get_own_child(db, parent, child_id)

    changes = data.model_dump(exclude_unset=True)

    if "first_name" in changes and changes["first_name"]:
        child.first_name = changes["first_name"].strip()

    if "birth_year" in changes:
        child.birth_year = changes["birth_year"]

    if "note" in changes:
        child.note = (changes["note"] or "").strip() or None

    await db.commit()
    await db.refresh(child)

    return child


@router.delete("/{child_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_child(
    child_id: int,
    parent: User = Depends(parent_only),
    db: AsyncSession = Depends(get_db),
):
    child = await _get_own_child(db, parent, child_id)

    # История занятий не должна терять имя ребёнка.
    has_bookings = await db.scalar(
        select(Booking.id).where(Booking.child_id == child.id).limit(1)
    )

    if has_bookings is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Child has bookings",
        )

    await db.delete(child)
    await db.commit()
