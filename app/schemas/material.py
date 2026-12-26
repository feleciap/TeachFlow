import re
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, field_validator

_URL = re.compile(r"^https?://[^\s]+$", re.IGNORECASE)

Visibility = Literal["staff", "all", "selected"]


def clean_url(value):
    """Только http(s): иначе в ссылку можно подсунуть javascript:."""
    value = (value or "").strip()

    if not value:
        return None

    if not _URL.match(value):
        raise ValueError("Invalid link")

    return value


class OnlineUpdate(BaseModel):
    online_link: Annotated[str | None, Field(max_length=500)] = None
    board_link: Annotated[str | None, Field(max_length=500)] = None

    @field_validator("online_link", "board_link", mode="before")
    @classmethod
    def _links(cls, value):
        return clean_url(value)


class OnlineStudent(BaseModel):
    student_id: int
    name: str
    online_link: str | None
    board_link: str | None


class OnlineRead(BaseModel):
    online_link: str | None
    board_link: str | None
    students: list[OnlineStudent]


class FolderCreate(BaseModel):
    name: Annotated[str, Field(min_length=1, max_length=100)]
    parent_id: int | None = None
    # Не указано: папка получает доступ родительской, а в корне — «только я».
    visibility: Visibility | None = None
    student_ids: list[int] = []


class FolderUpdate(BaseModel):
    name: Annotated[str | None, Field(min_length=1, max_length=100)] = None
    parent_id: int | None = None
    visibility: Visibility | None = None
    student_ids: list[int] | None = None
    # parent_id=None означает «не менять»; чтобы перенести в корень, передайте to_root=true.
    to_root: bool = False


class LinkCreate(BaseModel):
    title: Annotated[str, Field(min_length=1, max_length=150)]
    url: Annotated[str, Field(max_length=500)]

    @field_validator("url", mode="before")
    @classmethod
    def _url(cls, value):
        cleaned = clean_url(value)

        if cleaned is None:
            raise ValueError("Invalid link")

        return cleaned


class ItemUpdate(BaseModel):
    title: Annotated[str | None, Field(min_length=1, max_length=150)] = None
    folder_id: int | None = None


class ItemRead(BaseModel):
    id: int
    folder_id: int
    kind: str
    title: str
    url: str | None
    file_name: str | None
    size: int | None
    created_at: datetime


class FolderRead(BaseModel):
    id: int
    parent_id: int | None
    name: str
    visibility: str
    student_ids: list[int]
    items: list[ItemRead]


class MaterialsRead(BaseModel):
    folders: list[FolderRead]
    # Свободное место для учителя (байты).
    used_bytes: int | None = None
    limit_bytes: int | None = None
