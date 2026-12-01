from datetime import date, datetime, time
from typing import Annotated

from pydantic import BaseModel, Field

from app.models.booking import BookingStatus


class ChildCreate(BaseModel):
    first_name: Annotated[str, Field(min_length=1, max_length=100)]
    birth_year: Annotated[int | None, Field(ge=1990, le=2100)] = None
    note: Annotated[str | None, Field(max_length=500)] = None


class ChildUpdate(BaseModel):
    first_name: Annotated[str | None, Field(min_length=1, max_length=100)] = None
    birth_year: Annotated[int | None, Field(ge=1990, le=2100)] = None
    note: Annotated[str | None, Field(max_length=500)] = None


class ChildRead(BaseModel):
    id: int
    first_name: str
    birth_year: int | None
    note: str | None

    model_config = {"from_attributes": True}


class WorkingHoursItem(BaseModel):
    weekday: Annotated[int, Field(ge=0, le=6)]
    start: time
    end: time


class WorkingHoursUpdate(BaseModel):
    items: Annotated[list[WorkingHoursItem], Field(max_length=50)]


class WorkingHoursRead(BaseModel):
    weekday: int
    start: str
    end: str


class WorkingHoursResponse(BaseModel):
    lesson_minutes: int
    items: list[WorkingHoursRead]


class DayAvailability(BaseModel):
    date: date
    slots: list[str]


class AvailabilityRead(BaseModel):
    lesson_minutes: int
    days: list[DayAvailability]


class BookingCreate(BaseModel):
    start: datetime
    child_id: int | None = None
    note: Annotated[str | None, Field(max_length=500)] = None


class BookingStatusUpdate(BaseModel):
    status: BookingStatus


class BookingRead(BaseModel):
    id: int
    start: datetime
    end: datetime
    status: BookingStatus
    note: str | None
    client_name: str
    # Контакты видит только учитель.
    client_contact: str | None
    child_id: int | None
    child_name: str | None
