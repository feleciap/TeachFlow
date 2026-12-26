"""Чистые правила материалов: имена файлов, доступ, перенос папок. Без базы, поэтому легко проверяются."""
import os
import re

VISIBILITY_ALL = "all"
VISIBILITY_SELECTED = "selected"


def safe_file_name(name: str) -> str:
    """Имя для показа и скачивания: без путей и управляющих символов."""
    name = os.path.basename(name.replace("\\", "/"))
    name = re.sub(r"[\x00-\x1f\x7f\"<>|:*?]", "", name).strip().strip(".")

    return name[:200] or "file"


def extension_of(name: str) -> str:
    return name.rsplit(".", 1)[-1].lower() if "." in name else ""


def visible_to(
    visibility: str,
    selected: set[int],
    linked: set[int],
) -> bool:
    """Родитель видит папку, если она для всех (и он подтверждён) или есть общий выбранный ученик."""
    if not linked:
        return False

    if visibility == VISIBILITY_ALL:
        return True

    if visibility == VISIBILITY_SELECTED:
        return bool(selected & linked)

    return False


def would_cycle(folder_id: int, new_parent_id: int | None, parents: dict[int, int | None]) -> bool:
    """Нельзя перенести папку в саму себя или в свою подпапку."""
    current = new_parent_id

    while current is not None:
        if current == folder_id:
            return True

        current = parents.get(current)

    return False
