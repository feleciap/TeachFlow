from fastapi import APIRouter, Depends, HTTPException, Request, status
from fastapi.responses import FileResponse
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.context import Ctx, get_ctx
from app.api.dependencies.roles import require_staff
from app.core.config import settings
from app.database.session import get_db
from app.schemas.material import (
    FolderCreate,
    FolderUpdate,
    ItemUpdate,
    LinkCreate,
    MaterialsRead,
    OnlineRead,
    OnlineUpdate,
)
from app.services.material_service import MaterialService
from app.services.online_service import OnlineService

router = APIRouter(tags=["Materials"])


# --- онлайн-занятия: ссылки на видеозвонок и доску ---

@router.get("/online", response_model=OnlineRead)
async def read_online(ctx: Ctx = Depends(get_ctx), db: AsyncSession = Depends(get_db)):
    return await OnlineService(db, ctx.workspace_id).read(ctx.user, ctx.is_staff)


@router.put("/online", status_code=status.HTTP_204_NO_CONTENT)
async def update_online(
    data: OnlineUpdate,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    await OnlineService(db, ctx.workspace_id).update_workspace(data)


@router.put("/students/{student_id}/online", status_code=status.HTTP_204_NO_CONTENT)
async def update_student_online(
    student_id: int,
    data: OnlineUpdate,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    await OnlineService(db, ctx.workspace_id).update_student(student_id, data)


# --- материалы ---

@router.get("/materials", response_model=MaterialsRead)
async def list_materials(ctx: Ctx = Depends(get_ctx), db: AsyncSession = Depends(get_db)):
    """Учитель видит всё, родитель только папки, открытые ему."""
    return await MaterialService(db, ctx.workspace_id).listing(ctx.user, ctx.is_staff)


@router.post("/materials/folders", status_code=status.HTTP_204_NO_CONTENT)
async def create_folder(
    data: FolderCreate,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    await MaterialService(db, ctx.workspace_id).create_folder(data)


@router.patch("/materials/folders/{folder_id}", status_code=status.HTTP_204_NO_CONTENT)
async def update_folder(
    folder_id: int,
    data: FolderUpdate,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    await MaterialService(db, ctx.workspace_id).update_folder(folder_id, data)


@router.delete("/materials/folders/{folder_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_folder(
    folder_id: int,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    await MaterialService(db, ctx.workspace_id).delete_folder(folder_id)


@router.post("/materials/folders/{folder_id}/links", status_code=status.HTTP_204_NO_CONTENT)
async def add_link(
    folder_id: int,
    data: LinkCreate,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    await MaterialService(db, ctx.workspace_id).add_link(folder_id, data)


@router.post("/materials/folders/{folder_id}/files", status_code=status.HTTP_204_NO_CONTENT)
async def add_file(
    folder_id: int,
    name: str,
    request: Request,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    """Файл приходит как есть в теле запроса, имя в параметре name. Размер ограничен."""
    limit = settings.MATERIAL_MAX_FILE_MB * 1024 * 1024

    declared = request.headers.get("content-length")

    if declared is not None and declared.isdigit() and int(declared) > limit:
        raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="File too large")

    chunks: list[bytes] = []
    total = 0

    async for chunk in request.stream():
        total += len(chunk)

        if total > limit:
            raise HTTPException(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, detail="File too large")

        chunks.append(chunk)

    await MaterialService(db, ctx.workspace_id).add_file(folder_id, name, b"".join(chunks))


@router.patch("/materials/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def update_item(
    item_id: int,
    data: ItemUpdate,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    await MaterialService(db, ctx.workspace_id).update_item(item_id, data)


@router.delete("/materials/items/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_item(
    item_id: int,
    ctx: Ctx = Depends(require_staff),
    db: AsyncSession = Depends(get_db),
):
    await MaterialService(db, ctx.workspace_id).delete_item(item_id)


@router.get("/materials/items/{item_id}/file")
async def download_file(
    item_id: int,
    ctx: Ctx = Depends(get_ctx),
    db: AsyncSession = Depends(get_db),
):
    path, name = await MaterialService(db, ctx.workspace_id).file_for(ctx.user, ctx.is_staff, item_id)

    # Всегда как вложение и без угадывания типа: загруженный файл не должен выполняться в браузере.
    return FileResponse(
        path,
        filename=name,
        media_type="application/octet-stream",
        headers={"X-Content-Type-Options": "nosniff"},
    )
