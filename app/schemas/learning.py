from datetime import date, datetime
from typing import Annotated

from pydantic import BaseModel, Field, NaiveDatetime

from app.schemas.people import StudentBrief
from app.schemas.review import _Photos
from app.schemas.schedule import BookingRead, PackageSummary, PaymentRead

Text = Annotated[str, Field(min_length=1, max_length=2000)]


class HomeworkCreate(_Photos):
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
    answer_photos: list[str] = []


class HomeworkStaffRead(BaseModel):
    id: int
    lesson_start: datetime
    lesson_end: datetime
    lesson_title: str | None
    text: str
    due_date: date | None
    # Пусто: задание всей группе.
    student: StudentBrief | None
    photos: list[str] = []
    recipients: list[Recipient]


class HomeworkParentRead(BaseModel):
    id: int
    lesson_start: datetime
    lesson_title: str | None
    text: str
    due_date: date | None
    student: StudentBrief
    done: bool
    photos: list[str] = []
    answer_photos: list[str] = []


class DoneUpdate(_Photos):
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


class StudentHomework(BaseModel):
    """Задание на странице ученика: одна строка на одно задание этого ученика."""

    id: int
    lesson_start: datetime
    lesson_title: str | None
    text: str
    due_date: date | None
    done: bool
    photos: list[str] = []
    answer_photos: list[str] = []
    # True: задание всей группе занятия, False: лично этому ученику.
    group: bool


class StudentOverview(BaseModel):
    """Всё об ученике на одной странице. Заметка учителя приходит только сотрудникам."""

    student: StudentBrief
    birth_year: int | None
    staff_note: str | None
    lessons: list[BookingRead]
    homework: list[StudentHomework]
    # Сколько ещё не оплачено за занятия, которые не отменены и не отклонены (только записи с ценой).
    unpaid_total: int
    unpaid_count: int
    # Итоги по деньгам: начислено за прошедшие занятия, внесено, долг и переплата (аванс).
    charged: int = 0
    paid_total: int = 0
    debt: int = 0
    credit: int = 0
    payments: list[PaymentRead] = []
    package: PackageSummary = PackageSummary()
    # Ребёнок видит страницу без денег: учитель и родитель видят всё.
    limited: bool = False
