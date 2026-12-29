"""Абонемент: чистая арифметика остатка занятий (без базы данных)."""

from dataclasses import dataclass


@dataclass(frozen=True)
class PackageBalance:
    total: int  # куплено занятий
    used: int  # проведено (уже прошли и не отменены)
    planned: int  # назначено вперёд
    left: int  # осталось нераспределённых занятий (не меньше нуля)
    overdrawn: int  # сколько занятий сверх абонемента


def summarize(total: int, counted_past: int, counted_future: int) -> PackageBalance:
    taken = counted_past + counted_future
    left = max(total - taken, 0)

    return PackageBalance(
        total=total,
        used=counted_past,
        planned=counted_future,
        left=left,
        overdrawn=max(taken - total, 0),
    )


def room_for_new(total: int, counted: int) -> int:
    """Сколько занятий можно ещё назначить: отменённые занятия сюда возвращаются сами."""
    return max(total - counted, 0)
