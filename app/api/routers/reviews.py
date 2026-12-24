from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.context import Ctx
from app.api.dependencies.roles import require_role, require_staff
from app.database.session import get_db
from app.models.user import UserRole
from app.schemas.review import ExternalReviewCreate, HiddenUpdate, ReviewRead, ReviewsRead, ReviewWrite
from app.services.review_service import ReviewService
from app.services.workspace_service import WorkspaceService

router = APIRouter(tags=["Reviews"])


# Без входа: отзывы видны всем на странице учителя (скрытые не показываем).
@router.get("/public/{slug}/reviews", response_model=ReviewsRead)
async def public_reviews(slug: str, db: AsyncSession = Depends(get_db)):
    workspace = await WorkspaceService(db).by_slug(slug)

    if workspace is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Workspace not found")

    return await ReviewService(db, workspace.id).listing(include_hidden=False)


@router.get("/reviews/manage", response_model=ReviewsRead)
async def manage_reviews(ctx: Ctx = Depends(require_staff), db: AsyncSession = Depends(get_db)):
    """Для учителя: все отзывы, в том числе скрытые."""
    return await ReviewService(db, ctx.workspace_id).listing(include_hidden=True)


@router.get("/reviews/mine", response_model=ReviewRead | None)
async def my_review(
    ctx: Ctx = Depends(require_role(UserRole.PARENT)),
    db: AsyncSession = Depends(get_db),
):
    return await ReviewService(db, ctx.workspace_id).mine(ctx.user)


@router.put("/reviews/mine", response_model=ReviewRead)
async def write_review(
    data: ReviewWrite,
    ctx: Ctx = Depends(require_role(UserRole.PARENT)),
    db: AsyncSession = Depends(get_db),
):
    """Родитель пишет отзыв или правит свой прежний."""
    return await ReviewService(db, ctx.workspace_id).write(ctx.user, data)


@router.delete("/reviews/mine", status_code=status.HTTP_204_NO_CONTENT)
async def delete_my_review(
    ctx: Ctx = Depends(require_role(UserRole.PARENT)),
    db: AsyncSession = Depends(get_db),
):
    await ReviewService(db, ctx.workspace_id).delete_mine(ctx.user)


@router.post("/reviews/external", response_model=ReviewRead, status_code=status.HTTP_201_CREATED)
async def add_external_review(
    data: ExternalReviewCreate,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    """Учитель добавляет отзыв с другой площадки: ссылкой, скриншотом или текстом."""
    return await ReviewService(db, ctx.workspace_id).add_external(data)


@router.patch("/reviews/{review_id}", response_model=ReviewRead)
async def hide_review(
    review_id: int,
    data: HiddenUpdate,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    return await ReviewService(db, ctx.workspace_id).set_hidden(review_id, data.hidden)


@router.delete("/reviews/{review_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_review(
    review_id: int,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    await ReviewService(db, ctx.workspace_id).delete(review_id)
