from pydantic import BaseModel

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
    role: UserRole | None

    model_config = {
        "from_attributes": True
    }


class RoleUpdate(BaseModel):
    role: UserRole



# from pydantic import BaseModel


# class UserCreate(BaseModel):
#     telegram_id: int
#     username: str | None = None
#     first_name: str | None = None
#     last_name: str | None = None


# class UserRead(BaseModel):
#     id: int
#     telegram_id: int
#     username: str | None 
#     first_name: str | None 
#     last_name: str | None 

#     model_config = {
#         "from_attributes": True
#     }