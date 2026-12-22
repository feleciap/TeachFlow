import re
from datetime import datetime
from typing import Annotated, Literal

from pydantic import BaseModel, Field, field_validator

from app.models.user import UserRole


class WorkspaceCreate(BaseModel):
    name: Annotated[str, Field(min_length=1, max_length=120)]


class WorkspaceJoin(BaseModel):
    slug: Annotated[str, Field(min_length=3, max_length=32)]


class WorkspaceRead(BaseModel):
    """Пространство глазами того, кто в нём состоит."""

    id: int
    name: str
    slug: str
    role: UserRole
    # trial, active или expired (истёкший пробный период вычисляется на лету).
    plan: str
    trial_ends_at: datetime | None
    # Ссылки для родителей. Только у учителя и помощника.
    bot_link: str | None
    web_link: str | None
    about: str | None
    lesson_price: int | None
    city: str | None
    teaching_format: str | None
    contact_phone: str | None
    contact_telegram: str | None
    contact_whatsapp: str | None
    # Фото приходит только сотрудникам (для формы); остальным его отдаёт публичная страница.
    photo: str | None


TeachingFormat = Literal["in_person", "online", "both"]

MAX_PHOTO_LENGTH = 150_000

# Короткий адрес страницы учителя: латиница, цифры и дефис внутри, 4–32 символа.
_SLUG = re.compile(r"^[a-z0-9][a-z0-9-]{2,30}[a-z0-9]$")
RESERVED_SLUGS = frozenset(
    {"api", "admin", "t", "login", "logout", "static", "assets", "www", "app", "teachflow", "support", "help", "docs"}
)

_PHONE = re.compile(r"^[0-9+()\-\s]{5,20}$")
_TELEGRAM = re.compile(r"^[A-Za-z0-9_]{4,32}$")
_PHOTO = re.compile(r"^data:image/(jpeg|png|webp);base64,[A-Za-z0-9+/=]+$")


def _clean(value: str | None) -> str | None:
    if value is None:
        return None

    value = value.strip()

    return value or None


class WorkspaceUpdate(BaseModel):
    """Что учитель правит на своей странице. Передали поле: оно меняется (null или пусто: очищается).
    Не передали: остаётся как было."""

    name: Annotated[str | None, Field(min_length=1, max_length=120)] = None
    slug: str | None = None
    about: Annotated[str | None, Field(max_length=2000)] = None
    lesson_price: Annotated[int | None, Field(ge=0, le=1_000_000)] = None
    city: Annotated[str | None, Field(max_length=100)] = None
    teaching_format: TeachingFormat | None = None
    contact_phone: str | None = None
    contact_telegram: str | None = None
    contact_whatsapp: str | None = None
    photo: str | None = None

    @field_validator("slug", mode="before")
    @classmethod
    def _slug(cls, value):
        if value is None:
            return None

        value = str(value).strip().lower()

        if "--" in value or not _SLUG.match(value) or value in RESERVED_SLUGS:
            raise ValueError("Invalid link")

        return value

    @field_validator("about", "city", mode="before")
    @classmethod
    def _strip_text(cls, value):
        return _clean(value) if isinstance(value, str) or value is None else value

    @field_validator("contact_phone", mode="before")
    @classmethod
    def _phone(cls, value):
        value = _clean(value)

        if value is not None and not _PHONE.match(value):
            raise ValueError("Invalid phone")

        return value

    @field_validator("contact_telegram", mode="before")
    @classmethod
    def _telegram(cls, value):
        value = _clean(value)

        if value is None:
            return None

        for prefix in ("https://t.me/", "http://t.me/", "t.me/", "@"):
            if value.lower().startswith(prefix):
                value = value[len(prefix):]

        value = value.strip("/")

        if not _TELEGRAM.match(value):
            raise ValueError("Invalid Telegram username")

        return value

    @field_validator("contact_whatsapp", mode="before")
    @classmethod
    def _whatsapp(cls, value):
        value = _clean(value)

        if value is None:
            return None

        digits = re.sub(r"\D", "", value)

        if not 7 <= len(digits) <= 15:
            raise ValueError("Invalid WhatsApp number")

        return digits

    @field_validator("photo", mode="before")
    @classmethod
    def _photo(cls, value):
        value = _clean(value)

        if value is None:
            return None

        if len(value) > MAX_PHOTO_LENGTH or not _PHOTO.match(value):
            raise ValueError("Invalid photo")

        return value


class PublicWorkspace(BaseModel):
    """То, что видно без входа."""

    name: str
    about: str | None = None
    lesson_price: int | None = None
    city: str | None = None
    teaching_format: str | None = None
    contact_phone: str | None = None
    contact_telegram: str | None = None
    contact_whatsapp: str | None = None
    photo: str | None = None
