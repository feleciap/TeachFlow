from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field

from app.models.user import UserRole
from app.schemas.workspace import WorkspaceRead


class StudentCreate(BaseModel):
    first_name: Annotated[str, Field(min_length=1, max_length=100)]
    last_name: Annotated[str | None, Field(max_length=100)] = None
    birth_year: Annotated[int | None, Field(ge=1990, le=2100)] = None
    staff_note: Annotated[str | None, Field(max_length=1000)] = None


class StudentUpdate(BaseModel):
    first_name: Annotated[str | None, Field(min_length=1, max_length=100)] = None
    last_name: Annotated[str | None, Field(max_length=100)] = None
    birth_year: Annotated[int | None, Field(ge=1990, le=2100)] = None
    staff_note: Annotated[str | None, Field(max_length=1000)] = None
    archived: bool | None = None


class ParentBrief(BaseModel):
    link_id: int
    id: int
    name: str
    contact: str | None
    relation: str = "parent"


class StudentRead(BaseModel):
    id: int
    first_name: str
    last_name: str | None
    birth_year: int | None
    staff_note: str | None
    archived: bool
    parents: list[ParentBrief]


class StudentBrief(BaseModel):
    id: int
    first_name: str
    last_name: str | None


class InviteRead(BaseModel):
    token: str
    kind: str
    relation: str = "parent"
    expires_at: datetime
    bot_link: str | None
    web_link: str | None


class InvitePreview(BaseModel):
    kind: str
    student_name: str | None
    workspace_name: str
    relation: str = "parent"


class InviteAccepted(BaseModel):
    kind: str
    student: StudentBrief | None = None
    # Пространство, в которое человек вступил (фронтенд сразу его выбирает).
    workspace: WorkspaceRead


class ParentRequestCreate(BaseModel):
    child_name: Annotated[str, Field(min_length=1, max_length=200)]


class ParentRequestRead(BaseModel):
    id: int
    parent: ParentBrief
    requested_name: str | None
    created_at: datetime


class ApproveRequest(BaseModel):
    # None: создать нового ученика по имени из запроса.
    student_id: int | None = None


class MyRequestRead(BaseModel):
    id: int
    requested_name: str | None
    status: str


class MyStudentsRead(BaseModel):
    students: list[StudentBrief]
    requests: list[MyRequestRead]
    # Вошёл как ребёнок: расписание, домашка и материалы видит, а записывать и платить может только родитель.
    child_only: bool = False


class TeamMember(BaseModel):
    id: int
    name: str
    contact: str | None
    role: UserRole
