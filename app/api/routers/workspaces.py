from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.auth import get_current_user
from app.api.dependencies.context import Ctx
from app.api.dependencies.roles import require_owner
from app.database.session import get_db
from app.models.user import User
from app.schemas.workspace import (
    PublicWorkspace,
    WorkspaceCreate,
    WorkspaceJoin,
    WorkspaceRead,
    WorkspaceUpdate,
)
from app.services.workspace_service import WorkspaceService, to_read

router = APIRouter(tags=["Workspaces"])


@router.get("/workspaces/mine", response_model=list[WorkspaceRead])
async def my_workspaces(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Все пространства человека: своё (если он учитель) и те, куда он вступил."""
    return [to_read(m) for m in await WorkspaceService(db).memberships(user)]


@router.post("/workspaces", response_model=WorkspaceRead, status_code=status.HTTP_201_CREATED)
async def create_workspace(
    data: WorkspaceCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Учитель регистрирует своё пространство и получает пробный период."""
    return to_read(await WorkspaceService(db).create(user, data.name))


@router.patch("/workspaces/current", response_model=WorkspaceRead)
async def update_workspace(
    data: WorkspaceUpdate,
    ctx: Ctx = Depends(require_owner),
    db: AsyncSession = Depends(get_db),
):
    """Название, описание и цена: только владелец. Это то, что видно на странице учителя."""
    service = WorkspaceService(db)

    await service.update(ctx.workspace_id, data)

    memberships = await service.memberships(ctx.user)

    return to_read(next(m for m in memberships if m.workspace_id == ctx.workspace_id))


@router.post("/workspaces/join", response_model=WorkspaceRead)
async def join_workspace(
    data: WorkspaceJoin,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Родитель вступает по общей ссылке учителя."""
    return to_read(await WorkspaceService(db).join(user, data.slug))


# Без входа: гость на странице учителя видит только название.
@router.get("/public/{slug}/workspace", response_model=PublicWorkspace)
async def public_workspace(slug: str, db: AsyncSession = Depends(get_db)):
    workspace = await WorkspaceService(db).by_slug(slug)

    if workspace is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")

    return PublicWorkspace.model_validate(workspace, from_attributes=True)
