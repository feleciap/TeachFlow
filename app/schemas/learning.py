from datetime import date, datetime
from typing import Annotated

from pydantic import BaseModel, Field, NaiveDatetime

from app.schemas.people import StudentBrief

Text = Annotated[str, Field(min_length=1, max_length=2000)]


class HomeworkCreate(BaseModel):
    # По времени начала находим занятие.
    start: NaiveDatetime
    # None: всем, кто записан на это занятие.
    student_id: int | None = None
    text: Text
    due_date: date | None = None


class HomeworkUpdate(BaseModel):
    text: Annotated[str | None, Field(min_length=1, max_length=2000)] = None
    due_date: date | None = None
    clear_due_date: bool = False


class Recipient(BaseModel):
    student: StudentBrief
    done: bool


class HomeworkStaffRead(BaseModel):
    id: int
    lesson_start: datetime
    lesson_end: datetime
    lesson_title: str | None
    text: str
    due_date: date | None
    # Пусто: задание всей группе.
    student: StudentBrief | None
    recipients: list[Recipient]


class HomeworkParentRead(BaseModel):
    id: int
    lesson_start: datetime
    lesson_title: str | None
    text: str
    due_date: date | None
    student: StudentBrief
    done: bool


class DoneUpdate(BaseModel):
    student_id: int
    done: bool


class MessageCreate(BaseModel):
    text: Text


class MessageRead(BaseModel):
    id: int
    text: str
    created_at: datetime
    author_name: str
    # Роль автора: teacher, assistant или parent.
    author_role: str
    mine: bool
