from typing import Literal

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.context import Ctx
from app.api.dependencies.roles import require_owner, require_role, require_staff
from app.database.session import get_db
from app.models.user import User, UserRole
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
from app.services.invite_service import InviteService
from app.services.people_service import PeopleService
from app.services.workspace_service import to_read as workspace_to_read

router = APIRouter(tags=["People"])


# --- ученики (учитель и помощник) ---

@router.get("/students", response_model=list[StudentRead])
async def list_students(
    include_archived: bool = False,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return await PeopleService(db, ctx.workspace_id).list_students(include_archived)


@router.post("/students", response_model=StudentRead, status_code=status.HTTP_201_CREATED)
async def create_student(
    data: StudentCreate,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return await PeopleService(db, ctx.workspace_id).create_student(data)


@router.patch("/students/{student_id}", response_model=StudentRead)
async def update_student(
    student_id: int,
    data: StudentUpdate,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return await PeopleService(db, ctx.workspace_id).update_student(student_id, data)


@router.post("/students/{student_id}/invites", response_model=InviteRead, status_code=status.HTTP_201_CREATED)
async def create_parent_invite(
    student_id: int,
    relation: Literal["parent", "child"] = "parent",
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return await PeopleService(db, ctx.workspace_id).create_parent_invite(ctx.user, student_id, relation)


@router.delete("/students/{student_id}/parents/{link_id}", status_code=status.HTTP_204_NO_CONTENT)
async def unlink_parent(
    student_id: int,
    link_id: int,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    await PeopleService(db, ctx.workspace_id).unlink_parent(student_id, link_id)


# --- запросы родителей: видит и решает персонал ---

@router.get("/parent-requests", response_model=list[ParentRequestRead])
async def list_parent_requests(
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return await PeopleService(db, ctx.workspace_id).pending_requests()


@router.post("/parent-requests/{link_id}/approve", response_model=StudentRead)
async def approve_parent_request(
    link_id: int,
    data: ApproveRequest,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return await PeopleService(db, ctx.workspace_id).approve_request(link_id, data.student_id)


@router.post("/parent-requests/{link_id}/reject", status_code=status.HTTP_204_NO_CONTENT)
async def reject_parent_request(
    link_id: int,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    await PeopleService(db, ctx.workspace_id).reject_request(link_id)


# --- родитель: свои дети и запросы ---

@router.get("/my/students", response_model=MyStudentsRead)
async def my_students(
    ctx: Ctx = Depends(require_role(UserRole.PARENT)),
    db: AsyncSession = Depends(get_db),
):
    people = PeopleService(db, ctx.workspace_id)
    students, requests = await people.my_students(ctx.user)

    return MyStudentsRead(
        students=students,
        child_only=await people.child_only(ctx.user),
        requests=[
            MyRequestRead(id=link.id, requested_name=link.requested_name, status=link.status)
            for link in requests
        ],
    )


@router.post("/my/requests", response_model=MyRequestRead, status_code=status.HTTP_201_CREATED)
async def create_my_request(
    data: ParentRequestCreate,
    ctx: Ctx = Depends(require_role(UserRole.PARENT)),
    db: AsyncSession = Depends(get_db),
):
    link = await PeopleService(db, ctx.workspace_id).create_request(ctx.user, data.child_name)

    return MyRequestRead(id=link.id, requested_name=link.requested_name, status=link.status)


@router.delete("/my/requests/{link_id}", status_code=status.HTTP_204_NO_CONTENT)
async def cancel_my_request(
    link_id: int,
    ctx: Ctx = Depends(require_role(UserRole.PARENT)),
    db: AsyncSession = Depends(get_db),
):
    await PeopleService(db, ctx.workspace_id).cancel_request(ctx.user, link_id)


# --- приглашения ---

@router.get("/invites/{token}", response_model=InvitePreview)
async def preview_invite(token: str, db: AsyncSession = Depends(get_db)):
    kind, student_name, workspace_name, relation = await InviteService(db).preview(token)

    return InvitePreview(kind=kind, student_name=student_name, workspace_name=workspace_name, relation=relation)


@router.post("/invites/{token}/accept", response_model=InviteAccepted)
async def accept_invite(
    token: str,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    membership, kind, student = await InviteService(db).accept(user, token)

    return InviteAccepted(kind=kind, student=student, workspace=workspace_to_read(membership))


# --- команда (только учитель) ---

@router.get("/team", response_model=list[TeamMember])
async def list_team(
    ctx: Ctx = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
):
    return await PeopleService(db, ctx.workspace_id).team()


@router.post("/team/invites", response_model=InviteRead, status_code=status.HTTP_201_CREATED)
async def create_assistant_invite(
    ctx: Ctx = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
):
    return await PeopleService(db, ctx.workspace_id).create_assistant_invite(ctx.user)


@router.delete("/team/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_assistant(
    user_id: int,
    ctx: Ctx = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
):
    await PeopleService(db, ctx.workspace_id).remove_assistant(user_id)
