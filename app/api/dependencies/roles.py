from fastapi import Depends, HTTPException, status

from app.api.dependencies.context import Ctx, get_ctx
from app.models.user import UserRole


def _forbidden() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Not enough permissions",
    )


def require_role(*roles: UserRole):
    """Пускает только тех, у кого в этом пространстве одна из указанных ролей."""
    allowed = {role.value for role in roles}

    async def checker(ctx: Ctx = Depends(get_ctx)) -> Ctx:
        if ctx.role not in allowed:
            raise _forbidden()

        return ctx

    return checker


# Учитель или помощник.
require_staff = require_role(UserRole.TEACHER, UserRole.ASSISTANT)

# Только учитель (владелец пространства).
require_owner = require_role(UserRole.TEACHER)

# Родитель.
require_parent = require_role(UserRole.PARENT)
