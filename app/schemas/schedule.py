from datetime import date, datetime, time
from typing import Annotated, Literal

from pydantic import BaseModel, Field, NaiveDatetime

from app.schemas.people import StudentBrief

Capacity = Annotated[int, Field(ge=1, le=30)]
Title = Annotated[str | None, Field(max_length=100)]


class SlotItem(BaseModel):
    weekday: Annotated[int, Field(ge=0, le=6)]
    start: time
    end: time
    capacity: Capacity = 1
    title: Title = None


class SlotsUpdate(BaseModel):
    items: Annotated[list[SlotItem], Field(max_length=100)]


class SlotRead(BaseModel):
    weekday: int
    start: str
    end: str
    capacity: int
    title: str | None


class DayOffCreate(BaseModel):
    day: date
    note: Annotated[str | None, Field(max_length=200)] = None


class DayOffRead(BaseModel):
    day: date
    note: str | None


class PublicSlot(BaseModel):
    start: datetime
    end: datetime
    capacity: int
    seats_left: int
    title: str | None


class DayAvailability(BaseModel):
    date: date
    slots: list[PublicSlot]


class AvailabilityRead(BaseModel):
    days: list[DayAvailability]


class BookingCreate(BaseModel):
    start: NaiveDatetime
    student_id: int
    note: Annotated[str | None, Field(max_length=500)] = None


class BookingStatusUpdate(BaseModel):
    status: Literal["confirmed", "declined", "cancelled", "completed"]


class BookingRead(BaseModel):
    id: int
    status: str
    start: datetime
    end: datetime
    lesson_title: str | None
    student: StudentBrief
    note: str | None
    # Кто записал: видно только сотрудникам.
    booked_by: str | None
    price: int | None
    paid: bool


class PaymentUpdate(BaseModel):
    paid: bool | None = None
    price: Annotated[int | None, Field(ge=0, le=1_000_000)] = None


class LessonRead(BaseModel):
    start: datetime
    end: datetime
    capacity: int
    seats_left: int
    title: str | None
    source: str
    cancelled: bool
    bookings: list[BookingRead]


class LessonCreate(BaseModel):
    start: NaiveDatetime
    end: NaiveDatetime
    capacity: Capacity = 1
    title: Title = None


class LessonPatch(BaseModel):
    # По времени начала находим занятие: в базе его может ещё не быть.
    start: NaiveDatetime
    cancelled: bool | None = None
    capacity: Annotated[int | None, Field(ge=1, le=30)] = None
    title: Title = None


class EnrollmentCreate(BaseModel):
    weekday: Annotated[int, Field(ge=0, le=6)]
    start: time
    # Последний день. Не указан: без срока.
    until: date | None = None


class EnrollmentRead(BaseModel):
    id: int
    student_id: int
    weekday: int
    start: str
    end: str | None
    until: date | None = None


class PaymentCreate(BaseModel):
    amount: Annotated[int, Field(ge=1, le=1_000_000)]
    note: Annotated[str | None, Field(max_length=200)] = None


class PaymentRead(BaseModel):
    id: int
    amount: int
    note: str | None
    created_at: datetime
