import re
from typing import Annotated

from pydantic import AfterValidator, BaseModel, Field

from app.models.user import UserRole

_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def _normalize_email(value: str) -> str:
    email = value.strip().lower()

    if len(email) > 255 or not _EMAIL_RE.match(email):
        raise ValueError("Invalid email")

    return email


Email = Annotated[str, AfterValidator(_normalize_email)]
NewPassword = Annotated[str, Field(min_length=8, max_length=128)]


class TelegramAuth(BaseModel):
    # Сырая строка Telegram.WebApp.initData. Подпись проверяет backend.
    init_data: str


class EmailLogin(BaseModel):
    email: Email
    password: Annotated[str, Field(min_length=1, max_length=128)]


class EmailRegister(BaseModel):
    email: Email
    password: NewPassword
    first_name: Annotated[str, Field(min_length=1, max_length=100)]
    last_name: Annotated[str | None, Field(max_length=100)] = None
    role: UserRole


class EmailLink(BaseModel):
    email: Email
    password: NewPassword


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class RefreshRequest(BaseModel):
    refresh_token: str


class LogoutRequest(BaseModel):
    refresh_token: str




# from pydantic import BaseModel


# class TelegramAuth(BaseModel):
#     telegram_id: int 
#     username: str | None = None
#     first_name: str | None = None
#     last_name: str | None = None


# class TokenResponse(BaseModel):
#     access_token: str
#     refresh_token: str
#     token_type: str = "bearer"


# class RefreshRequest(BaseModel):
#     refresh_token: str


# class LogoutRequest(BaseModel):
#     refresh_token: str