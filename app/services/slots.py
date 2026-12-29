"""Чистая логика расписания: без базы данных и без FastAPI, поэтому её легко проверять тестами.

Занятие (occurrence) однозначно определяется временем начала. Оно берётся из недельного
шаблона либо создано учителем вручную. В базе занятие появляется (материализуется) только
когда на него кто-то записывается или учитель его отменяет.
"""

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone

MIN_CAPACITY = 1
MAX_CAPACITY = 30

# Какие смены статуса записи разрешены. Ключ: текущий статус, значение: куда можно перейти.
STAFF_TRANSITIONS: dict[str, set[str]] = {
    "pending": {"confirmed", "declined", "cancelled"},
    "confirmed": {"completed", "cancelled"},
}

PARENT_TRANSITIONS: dict[str, set[str]] = {
    "pending": {"cancelled"},
    "confirmed": {"cancelled"},
}


@dataclass(frozen=True)
class SlotTemplate:
    """Занятие недельного шаблона. weekday: 0 = понедельник."""

    weekday: int
    start: time
    end: time
    capacity: int
    title: str | None = None
    # Шаблон действует с этой даты (включительно). None: с начала времён.
    valid_from: date | None = None


@dataclass(frozen=True)
class LessonInfo:
    """Занятие, которое уже есть в базе."""

    id: int
    start: datetime
    end: datetime
    capacity: int
    title: str | None
    source: str  # "template" или "manual"
    cancelled: bool


@dataclass(frozen=True)
class Occurrence:
    start: datetime
    end: datetime
    capacity: int
    title: str | None
    source: str
    cancelled: bool
    # None: занятие пока существует только в расписании, строки в базе нет.
    lesson_id: int | None = None


def local_now(offset_minutes: int) -> datetime:
    """Текущее местное время как наивный datetime."""
    utc_now = datetime.now(timezone.utc).replace(tzinfo=None)

    return utc_now + timedelta(minutes=offset_minutes)


def intervals_overlap(
    first_start: datetime,
    first_end: datetime,
    second_start: datetime,
    second_end: datetime,
) -> bool:
    return first_start < second_end and second_start < first_end


def validate_templates(templates: list[SlotTemplate]) -> str | None:
    """Вернуть код ошибки или None, если шаблон корректен."""
    by_weekday: dict[int, list[SlotTemplate]] = {}

    for item in templates:
        if not 0 <= item.weekday <= 6:
            return "Invalid slot"

        if item.start >= item.end:
            return "Invalid slot"

        if not MIN_CAPACITY <= item.capacity <= MAX_CAPACITY:
            return "Invalid slot"

        by_weekday.setdefault(item.weekday, []).append(item)

    for items in by_weekday.values():
        ordered = sorted(items, key=lambda item: item.start)

        for previous, current in zip(ordered, ordered[1:]):
            if previous.end > current.start:
                return "Slots overlap"

    return None


def build_occurrences(
    first_day: date,
    last_day: date,
    templates: list[SlotTemplate],
    days_off: set[date],
    lessons: list[LessonInfo],
) -> list[Occurrence]:
    """Все занятия за период, включая отменённые, отсортированные по времени.

    Занятие из базы всегда главнее шаблона: так уже сделанные записи не меняются,
    если учитель потом правит шаблон. В выходные дни не показывается ничего.
    """
    by_weekday: dict[int, list[SlotTemplate]] = {}

    for template in templates:
        by_weekday.setdefault(template.weekday, []).append(template)

    result: dict[datetime, Occurrence] = {}

    day = first_day

    while day <= last_day:
        if day not in days_off:
            for template in by_weekday.get(day.weekday(), []):
                if template.valid_from is not None and day < template.valid_from:
                    continue

                start = datetime.combine(day, template.start)

                result[start] = Occurrence(
                    start=start,
                    end=datetime.combine(day, template.end),
                    capacity=template.capacity,
                    title=template.title,
                    source="template",
                    cancelled=False,
                )

        day += timedelta(days=1)

    for lesson in lessons:
        lesson_day = lesson.start.date()

        if not first_day <= lesson_day <= last_day or lesson_day in days_off:
            continue

        result[lesson.start] = Occurrence(
            start=lesson.start,
            end=lesson.end,
            capacity=lesson.capacity,
            title=lesson.title,
            source=lesson.source,
            cancelled=lesson.cancelled,
            lesson_id=lesson.id,
        )

    return sorted(result.values(), key=lambda occurrence: occurrence.start)


def seats_left(capacity: int, taken: int) -> int:
    return max(0, capacity - taken)


def can_change_status(
    actor: str,
    current: str,
    new: str,
    start_at: datetime,
    now: datetime,
) -> bool:
    """actor: 'staff' (учитель или помощник) или 'parent'. Провести занятие можно только после начала."""
    table = STAFF_TRANSITIONS if actor == "staff" else PARENT_TRANSITIONS

    if new not in table.get(current, set()):
        return False

    if new == "completed" and start_at > now:
        return False

    return True


def split_child_name(full_name: str) -> tuple[str, str | None]:
    """«Маша Иванова» -> («Маша», «Иванова»). Всё после первого слова считаем фамилией."""
    parts = full_name.strip().split(None, 1)

    if not parts:
        return "", None

    return parts[0], (parts[1] if len(parts) > 1 else None)
