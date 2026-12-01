"""Чистая логика расписания: без базы данных и без FastAPI, поэтому легко проверять тестами."""

from datetime import date, datetime, time, timedelta, timezone

# Какие смены статуса разрешены. Ключ: текущий статус, значение: куда можно перейти.
TEACHER_TRANSITIONS: dict[str, set[str]] = {
    "pending": {"confirmed", "declined", "cancelled"},
    "confirmed": {"completed", "cancelled"},
}

CLIENT_TRANSITIONS: dict[str, set[str]] = {
    "pending": {"cancelled"},
    "confirmed": {"cancelled"},
}


def local_now(offset_minutes: int) -> datetime:
    """Текущее местное время как наивный datetime."""
    utc_now = datetime.now(timezone.utc).replace(tzinfo=None)

    return utc_now + timedelta(minutes=offset_minutes)


def generate_day_slots(
    day: date,
    windows: list[tuple[time, time]],
    lesson_minutes: int,
) -> list[datetime]:
    """Начала занятий внутри окон приёма. Занятие должно целиком помещаться в окно."""
    step = timedelta(minutes=lesson_minutes)
    starts: set[datetime] = set()

    for window_start, window_end in windows:
        current = datetime.combine(day, window_start)
        limit = datetime.combine(day, window_end)

        while current + step <= limit:
            starts.add(current)
            current += step

    return sorted(starts)


def free_slots_for_range(
    first_day: date,
    last_day: date,
    windows_by_weekday: dict[int, list[tuple[time, time]]],
    lesson_minutes: int,
    busy_starts: set[datetime],
    now: datetime,
) -> dict[date, list[datetime]]:
    """Свободное время по дням. Дни без свободного времени в результат не попадают."""
    result: dict[date, list[datetime]] = {}
    day = first_day

    while day <= last_day:
        windows = windows_by_weekday.get(day.weekday(), [])

        free = [
            start
            for start in generate_day_slots(day, windows, lesson_minutes)
            if start > now and start not in busy_starts
        ]

        if free:
            result[day] = free

        day += timedelta(days=1)

    return result


def windows_overlap(windows: list[tuple[time, time]]) -> bool:
    ordered = sorted(windows)

    return any(
        previous_end > next_start
        for (_, previous_end), (next_start, _) in zip(ordered, ordered[1:])
    )


def can_change_status(
    actor: str,
    current: str,
    new: str,
    start_at: datetime,
    now: datetime,
) -> bool:
    """actor: 'teacher' или 'client'. Завершить занятие можно только после его начала."""
    table = TEACHER_TRANSITIONS if actor == "teacher" else CLIENT_TRANSITIONS

    if new not in table.get(current, set()):
        return False

    if new == "completed" and start_at > now:
        return False

    return True
