from fastapi import Depends, HTTPException, status

from app.api.dependencies.auth import get_current_user
from app.models.user import STAFF_ROLES, User, UserRole


def _forbidden() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Not enough permissions",
    )


def require_role(*roles: UserRole):
    """Пускает только пользователей с одной из указанных ролей."""
    allowed = {role.value for role in roles}

    async def checker(user: User = Depends(get_current_user)) -> User:
        if user.role not in allowed:
            raise _forbidden()

        return user

    return checker


async def require_staff(user: User = Depends(get_current_user)) -> User:
    """Учитель или помощник."""
    if user.role not in STAFF_ROLES:
        raise _forbidden()

    return user


async def require_owner(user: User = Depends(get_current_user)) -> User:
    """Только учитель (владелец установки)."""
    if user.role != UserRole.TEACHER.value:
        raise _forbidden()

    return user