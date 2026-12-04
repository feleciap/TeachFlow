from typing import Annotated

from pydantic import BaseModel, Field

from app.models.user import UserRole


class UserCreate(BaseModel):
    telegram_id: int
    username: str | None = None
    first_name: str | None = None
    last_name: str | None = None


class UserRead(BaseModel):
    id: int
    telegram_id: int | None
    email: str | None
    username: str | None
    first_name: str | None
    last_name: str | None
    role: UserRole

    model_config = {"from_attributes": True}


class ProfileUpdate(BaseModel):
    first_name: Annotated[str, Field(min_length=1, max_length=100)]
    last_name: Annotated[str | None, Field(max_length=100)] = None
