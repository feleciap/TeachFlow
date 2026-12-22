from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Header, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import get_current_user
from app.database.session import get_db
from app.models.user import STAFF_ROLES, User, UserRole
from app.models.workspace import Membership, Workspace


@dataclass
class Ctx:
    """Кто делает запрос и в каком пространстве. Через workspace_id сервисы отделяют данные учителей друг от друга."""

    user: User
    workspace: Workspace
    role: str

    @property
    def workspace_id(self) -> int:
        return self.workspace.id

    @property
    def is_staff(self) -> bool:
        return self.role in STAFF_ROLES

    @property
    def is_owner(self) -> bool:
        return self.role == UserRole.TEACHER.value


async def get_ctx(
    workspace_header: Annotated[int | None, Header(alias="X-Workspace-Id")] = None,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Ctx:
    """Пространство берётся из заголовка X-Workspace-Id. Без заголовка подойдёт единственное
    пространство человека. Чужое пространство выбрать нельзя: нужно членство."""
    result = await db.execute(select(Membership).where(Membership.user_id == user.id))
    memberships = list(result.scalars().unique())

    if workspace_header is not None:
        membership = next((m for m in memberships if m.workspace_id == workspace_header), None)

        if membership is None:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not a member of this workspace",
            )
    elif len(memberships) == 1:
        membership = memberships[0]
    elif not memberships:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="No workspace",
        )
    else:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Workspace required",
        )

    return Ctx(user=user, workspace=membership.workspace, role=membership.role)
