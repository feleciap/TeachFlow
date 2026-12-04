from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.roles import require_owner, require_role, require_staff
from app.database.session import get_db
from app.models.user import User, UserRole
from app.repositories.user_repo import UserRepository
from app.schemas.people import (
    ApproveRequest,
    InviteAccepted,
    InvitePreview,
    InviteRead,
    MyRequestRead,
    MyStudentsRead,
    ParentRequestCreate,
    ParentRequestRead,
    StudentCreate,
    StudentRead,
    StudentUpdate,
    TeamMember,
)
from app.services.people_service import PeopleService

router = APIRouter(tags=["People"])


# --- ученики (учитель и помощник) ---

@router.get("/students", response_model=list[StudentRead])
async def list_students(
    include_archived: bool = False,
    _: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return await PeopleService(db).list_students(include_archived)


@router.post("/students", response_model=StudentRead, status_code=status.HTTP_201_CREATED)
async def create_student(
    data: StudentCreate,
    _: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return await PeopleService(db).create_student(data)


@router.patch("/students/{student_id}", response_model=StudentRead)
async def update_student(
    student_id: int,
    data: StudentUpdate,
    _: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return await PeopleService(db).update_student(student_id, data)


@router.post("/students/{student_id}/invites", response_model=InviteRead, status_code=status.HTTP_201_CREATED)
async def create_parent_invite(
    student_id: int,
    staff: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return await PeopleService(db).create_parent_invite(staff, student_id)


@router.delete("/students/{student_id}/parents/{link_id}", status_code=status.HTTP_204_NO_CONTENT)
async def unlink_parent(
    student_id: int,
    link_id: int,
    _: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    await PeopleService(db).unlink_parent(student_id, link_id)


# --- запросы родителей: видит и решает персонал ---

@router.get("/parent-requests", response_model=list[ParentRequestRead])
async def list_parent_requests(
    _: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return await PeopleService(db).pending_requests()


@router.post("/parent-requests/{link_id}/approve", response_model=StudentRead)
async def approve_parent_request(
    link_id: int,
    data: ApproveRequest,
    _: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return await PeopleService(db).approve_request(link_id, data.student_id)


@router.post("/parent-requests/{link_id}/reject", status_code=status.HTTP_204_NO_CONTENT)
async def reject_parent_request(
    link_id: int,
    _: User = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    await PeopleService(db).reject_request(link_id)


# --- родитель: свои дети и запросы ---

@router.get("/my/students", response_model=MyStudentsRead)
async def my_students(
    parent: User = Depends(require_role(UserRole.PARENT)),
    db: AsyncSession = Depends(get_db),
):
    students, requests = await PeopleService(db).my_students(parent)

    return MyStudentsRead(
        students=students,
        requests=[
            MyRequestRead(id=link.id, requested_name=link.requested_name, status=link.status)
            for link in requests
        ],
    )


@router.post("/my/requests", response_model=MyRequestRead, status_code=status.HTTP_201_CREATED)
async def create_my_request(
    data: ParentRequestCreate,
    parent: User = Depends(require_role(UserRole.PARENT)),
    db: AsyncSession = Depends(get_db),
):
    link = await PeopleService(db).create_request(parent, data.child_name)

    return MyRequestRead(id=link.id, requested_name=link.requested_name, status=link.status)


@router.delete("/my/requests/{link_id}", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_my_request(
    link_id: int,
    parent: User = Depends(require_role(UserRole.PARENT)),
    db: AsyncSession = Depends(get_db),
):
    await PeopleService(db).cancel_request(parent, link_id)


# --- приглашения ---

@router.get("/invites/{token}", response_model=InvitePreview)
async def preview_invite(token: str, db: AsyncSession = Depends(get_db)):
    kind, student_name = await PeopleService(db).preview_invite(token)

    return InvitePreview(kind=kind, student_name=student_name)


@router.post("/invites/{token}/accept", response_model=InviteAccepted)
async def accept_invite(
    token: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    kind, student = await PeopleService(db).accept_invite(user, token)

    return InviteAccepted(kind=kind, student=student)


# --- команда (только учитель) ---

@router.get("/team", response_model=list[TeamMember])
async def list_team(
    _: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
):
    staff = await UserRepository(db).list_staff()

    return await PeopleService(db).team(staff)


@router.post("/team/invites", response_model=InviteRead, status_code=status.HTTP_201_CREATED)
async def create_assistant_invite(
    owner: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
):
    return await PeopleService(db).create_assistant_invite(owner)


@router.delete("/team/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_assistant(
    user_id: int,
    _: User = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
):
    await PeopleService(db).remove_assistant(user_id)
