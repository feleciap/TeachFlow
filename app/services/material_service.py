import asyncio
import uuid
from pathlib import Path

from fastapi import HTTPException, status
from sqlalchemy import delete, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.material import (
    VISIBILITY_SELECTED,
    VISIBILITY_STAFF,
    MaterialAccess,
    MaterialFolder,
    MaterialItem,
)
from app.models.student import Student
from app.models.user import User
from app.schemas.material import (
    FolderCreate,
    FolderRead,
    FolderUpdate,
    ItemRead,
    ItemUpdate,
    LinkCreate,
    MaterialsRead,
)
from app.services.learning_service import LearningService
from app.services.material_rules import extension_of, safe_file_name, visible_to, would_cycle

# Какие файлы можно загружать. Скачиваются они всегда как вложение, а не открываются в браузере.
ALLOWED_EXTENSIONS = frozenset(
    {
        "pdf", "doc", "docx", "odt", "rtf", "txt", "xls", "xlsx", "ods", "csv", "ppt", "pptx", "odp",
        "png", "jpg", "jpeg", "gif", "webp", "mp3", "m4a", "wav", "mp4", "mov", "zip", "epub", "djvu", "fb2",
    }
)


def _error(code: int, detail: str) -> HTTPException:
    return HTTPException(status_code=code, detail=detail)


class MaterialService:
    def __init__(self, session: AsyncSession, ws: int):
        self.session = session
        self.ws = ws
        self.root = Path(settings.MATERIALS_DIR) / str(ws)

    # --- чтение ---

    async def _folders(self) -> list[MaterialFolder]:
        result = await self.session.execute(
            select(MaterialFolder).where(MaterialFolder.workspace_id == self.ws).order_by(MaterialFolder.name)
        )

        return list(result.scalars())

    async def _access(self) -> dict[int, set[int]]:
        result = await self.session.execute(
            select(MaterialAccess.folder_id, MaterialAccess.student_id)
            .join(MaterialFolder, MaterialFolder.id == MaterialAccess.folder_id)
            .where(MaterialFolder.workspace_id == self.ws)
        )
        access: dict[int, set[int]] = {}

        for folder_id, student_id in result.all():
            access.setdefault(folder_id, set()).add(student_id)

        return access

    async def _used(self) -> int:
        return int(
            await self.session.scalar(
                select(func.coalesce(func.sum(MaterialItem.size), 0)).where(MaterialItem.workspace_id == self.ws)
            )
            or 0
        )

    async def listing(self, user: User, staff: bool) -> MaterialsRead:
        folders = await self._folders()
        access = await self._access()

        linked: set[int] = set()

        if not staff:
            linked = await LearningService(self.session, self.ws)._linked_student_ids(user)
            folders = [f for f in folders if visible_to(f.visibility, access.get(f.id, set()), linked)]

        ids = [f.id for f in folders]
        items: dict[int, list[ItemRead]] = {}

        if ids:
            rows = await self.session.execute(
                select(MaterialItem)
                .where(MaterialItem.workspace_id == self.ws, MaterialItem.folder_id.in_(ids))
                .order_by(MaterialItem.created_at.desc(), MaterialItem.id.desc())
            )

            for item in rows.scalars():
                items.setdefault(item.folder_id, []).append(self._item_read(item))

        return MaterialsRead(
            folders=[
                FolderRead(
                    id=f.id,
                    parent_id=f.parent_id,
                    name=f.name,
                    visibility=f.visibility,
                    # Родителям список учеников не показываем.
                    student_ids=sorted(access.get(f.id, set())) if staff else [],
                    items=items.get(f.id, []),
                )
                for f in folders
            ],
            used_bytes=await self._used() if staff else None,
            limit_bytes=settings.MATERIAL_MAX_TOTAL_MB * 1024 * 1024 if staff else None,
        )

    @staticmethod
    def _item_read(item: MaterialItem) -> ItemRead:
        return ItemRead(
            id=item.id,
            folder_id=item.folder_id,
            kind=item.kind,
            title=item.title,
            url=item.url,
            file_name=item.file_name,
            size=item.size,
            created_at=item.created_at,
        )

    # --- папки ---

    async def _folder(self, folder_id: int) -> MaterialFolder:
        folder = await self.session.get(MaterialFolder, folder_id)

        if folder is None or folder.workspace_id != self.ws:
            raise _error(status.HTTP_404_NOT_FOUND, "Folder not found")

        return folder

    async def _valid_students(self, student_ids: list[int]) -> set[int]:
        if not student_ids:
            return set()

        result = await self.session.execute(
            select(Student.id).where(Student.workspace_id == self.ws, Student.id.in_(set(student_ids)))
        )

        return set(result.scalars())

    async def _set_access(self, folder: MaterialFolder, student_ids: list[int]) -> None:
        await self.session.execute(delete(MaterialAccess).where(MaterialAccess.folder_id == folder.id))

        if folder.visibility == VISIBILITY_SELECTED:
            for student_id in await self._valid_students(student_ids):
                self.session.add(MaterialAccess(folder_id=folder.id, student_id=student_id))

    async def create_folder(self, data: FolderCreate) -> None:
        visibility = data.visibility
        student_ids = list(data.student_ids)

        if data.parent_id is not None:
            parent = await self._folder(data.parent_id)

            # Подпапка по умолчанию открыта тем же людям, что и родительская.
            if visibility is None:
                visibility = parent.visibility
                student_ids = sorted((await self._access()).get(parent.id, set()))

        folder = MaterialFolder(
            workspace_id=self.ws,
            parent_id=data.parent_id,
            name=data.name.strip(),
            visibility=visibility or VISIBILITY_STAFF,
        )
        self.session.add(folder)
        await self.session.flush()
        await self._set_access(folder, student_ids)
        await self.session.commit()

    async def update_folder(self, folder_id: int, data: FolderUpdate) -> None:
        folder = await self._folder(folder_id)

        if data.name is not None:
            folder.name = data.name.strip()

        if data.to_root or data.parent_id is not None:
            new_parent = None if data.to_root else data.parent_id

            if new_parent is not None:
                await self._folder(new_parent)

            parents = {f.id: f.parent_id for f in await self._folders()}

            if would_cycle(folder.id, new_parent, parents):
                raise _error(status.HTTP_400_BAD_REQUEST, "Cannot move folder here")

            folder.parent_id = new_parent

        if data.visibility is not None:
            folder.visibility = data.visibility

        if data.visibility is not None or data.student_ids is not None:
            current = sorted((await self._access()).get(folder.id, set()))
            await self._set_access(folder, data.student_ids if data.student_ids is not None else current)

        await self.session.commit()

    async def delete_folder(self, folder_id: int) -> None:
        await self._folder(folder_id)

        folders = await self._folders()
        children: dict[int | None, list[int]] = {}

        for f in folders:
            children.setdefault(f.parent_id, []).append(f.id)

        doomed: list[int] = []
        stack = [folder_id]

        while stack:
            current = stack.pop()
            doomed.append(current)
            stack.extend(children.get(current, []))

        stored = list(
            (
                await self.session.execute(
                    select(MaterialItem.stored_name).where(
                        MaterialItem.workspace_id == self.ws,
                        MaterialItem.folder_id.in_(doomed),
                        MaterialItem.stored_name.is_not(None),
                    )
                )
            ).scalars()
        )

        await self.session.execute(delete(MaterialFolder).where(MaterialFolder.id == folder_id))
        await self.session.commit()

        for name in stored:
            await asyncio.to_thread(self._remove_file, name)

    # --- материалы ---

    async def add_link(self, folder_id: int, data: LinkCreate) -> None:
        await self._folder(folder_id)

        self.session.add(
            MaterialItem(
                workspace_id=self.ws,
                folder_id=folder_id,
                kind="link",
                title=data.title.strip(),
                url=data.url,
            )
        )
        await self.session.commit()

    async def add_file(self, folder_id: int, original_name: str, content: bytes) -> None:
        await self._folder(folder_id)

        name = safe_file_name(original_name)

        if extension_of(name) not in ALLOWED_EXTENSIONS:
            raise _error(status.HTTP_400_BAD_REQUEST, "File type not allowed")

        if not content:
            raise _error(status.HTTP_400_BAD_REQUEST, "File is empty")

        if await self._used() + len(content) > settings.MATERIAL_MAX_TOTAL_MB * 1024 * 1024:
            raise _error(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE, "Storage is full")

        stored = uuid.uuid4().hex
        await asyncio.to_thread(self._write_file, stored, content)

        self.session.add(
            MaterialItem(
                workspace_id=self.ws,
                folder_id=folder_id,
                kind="file",
                title=name,
                stored_name=stored,
                file_name=name,
                size=len(content),
            )
        )
        await self.session.commit()

    def _write_file(self, stored: str, content: bytes) -> None:
        self.root.mkdir(parents=True, exist_ok=True)
        (self.root / stored).write_bytes(content)

    def _remove_file(self, stored: str) -> None:
        try:
            (self.root / stored).unlink(missing_ok=True)
        except OSError:
            pass

    async def _item(self, item_id: int) -> MaterialItem:
        item = await self.session.get(MaterialItem, item_id)

        if item is None or item.workspace_id != self.ws:
            raise _error(status.HTTP_404_NOT_FOUND, "Material not found")

        return item

    async def update_item(self, item_id: int, data: ItemUpdate) -> None:
        item = await self._item(item_id)

        if data.title is not None:
            item.title = data.title.strip()

        if data.folder_id is not None:
            await self._folder(data.folder_id)
            item.folder_id = data.folder_id

        await self.session.commit()

    async def delete_item(self, item_id: int) -> None:
        item = await self._item(item_id)
        stored = item.stored_name

        await self.session.delete(item)
        await self.session.commit()

        if stored:
            await asyncio.to_thread(self._remove_file, stored)

    async def file_for(self, user: User, staff: bool, item_id: int) -> tuple[Path, str]:
        """Путь к файлу и имя для скачивания, если у человека есть доступ к папке."""
        item = await self._item(item_id)

        if item.kind != "file" or not item.stored_name:
            raise _error(status.HTTP_404_NOT_FOUND, "Material not found")

        if not staff:
            folder = await self._folder(item.folder_id)
            access = (await self._access()).get(folder.id, set())
            linked = await LearningService(self.session, self.ws)._linked_student_ids(user)

            if not visible_to(folder.visibility, access, linked):
                raise _error(status.HTTP_404_NOT_FOUND, "Material not found")

        path = self.root / item.stored_name

        if not path.is_file():
            raise _error(status.HTTP_404_NOT_FOUND, "Material not found")

        return path, item.file_name or "file"
