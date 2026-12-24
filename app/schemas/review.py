import re
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, Field, field_validator

MAX_PHOTOS = 3
MAX_PHOTO_LENGTH = 150_000
_IMAGE = re.compile(r"^data:image/(jpeg|png|webp);base64,[A-Za-z0-9+/=]+$")
_URL = re.compile(r"^https?://[^\s]+$", re.IGNORECASE)


def _check_photos(value: list[str]) -> list[str]:
    for photo in value:
        if len(photo) > MAX_PHOTO_LENGTH or not _IMAGE.match(photo):
            raise ValueError("Invalid photo")

    return value


class _Photos(BaseModel):
    photos: Annotated[list[str], Field(max_length=MAX_PHOTOS)] = []

    @field_validator("photos")
    @classmethod
    def _photos(cls, value: list[str]) -> list[str]:
        return _check_photos(value)


class ReviewWrite(_Photos):
    """Отзыв родителя."""

    rating: Annotated[int, Field(ge=1, le=5)]
    text: Annotated[str, Field(min_length=3, max_length=2000)]


class ExternalReviewCreate(_Photos):
    """Отзыв с другой площадки: нужен хотя бы текст, ссылка или картинка."""

    author_name: Annotated[str, Field(min_length=1, max_length=80)]
    text: Annotated[str | None, Field(max_length=2000)] = None
    source: Annotated[str | None, Field(max_length=60)] = None
    link: Annotated[str | None, Field(max_length=500)] = None
    rating: Annotated[int | None, Field(ge=1, le=5)] = None

    @field_validator("link", mode="before")
    @classmethod
    def _link(cls, value):
        value = (value or "").strip()

        if not value:
            return None

        # Только http(s): иначе в ссылку можно подсунуть javascript:.
        if not _URL.match(value):
            raise ValueError("Invalid link")

        return value

    @field_validator("text", "source", mode="before")
    @classmethod
    def _blank(cls, value):
        value = (value or "").strip()

        return value or None


class HiddenUpdate(BaseModel):
    hidden: bool


class ReviewRead(BaseModel):
    id: int
    kind: str
    author_name: str
    rating: int | None
    text: str | None
    source: str | None
    link: str | None
    photos: list[str]
    hidden: bool
    created_at: datetime


class ReviewsRead(BaseModel):
    average: float | None
    count: int
    items: list[ReviewRead]
