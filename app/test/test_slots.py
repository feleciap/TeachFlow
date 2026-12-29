"""Проверки логики расписания, кодов подтверждения и правила владельца.
Запуск из корня репозитория, без внешних библиотек:
    python3 -m app.test.test_slots
"""

import asyncio
from datetime import date, datetime, time

from app.services.slots import (
    LessonInfo,
    SlotTemplate,
    build_occurrences,
    can_change_status,
    intervals_overlap,
    seats_left,
    split_child_name,
    validate_templates,
)
from app.services.verification import (
    MAX_ATTEMPTS,
    CodeCooldown,
    TooManyCodes,
    VerificationService,
)

MONDAY = date(2026, 12, 7)
TUESDAY = date(2026, 12, 8)


def dt(day: date, hour: int, minute: int = 0) -> datetime:
    return datetime(day.year, day.month, day.day, hour, minute)


# --- расписание ---


def test_templates_allow_any_start_and_length():
    templates = [
        SlotTemplate(0, time(14, 15), time(15, 0), 1),
        SlotTemplate(0, time(15, 30), time(17, 0), 4, "Группа"),
    ]
    result = build_occurrences(MONDAY, MONDAY, templates, set(), [])
    assert [(o.start, o.end, o.capacity, o.title) for o in result] == [
        (dt(MONDAY, 14, 15), dt(MONDAY, 15, 0), 1, None),
        (dt(MONDAY, 15, 30), dt(MONDAY, 17, 0), 4, "Группа"),
    ]


def test_other_weekday_has_no_occurrences():
    templates = [SlotTemplate(0, time(14, 0), time(15, 0), 1)]
    assert build_occurrences(TUESDAY, TUESDAY, templates, set(), []) == []


def test_day_off_hides_everything_that_day():
    templates = [SlotTemplate(0, time(14, 0), time(15, 0), 1)]
    manual = LessonInfo(5, dt(MONDAY, 18, 0), dt(MONDAY, 19, 0), 2, None, "manual", False)
    assert build_occurrences(MONDAY, MONDAY, templates, {MONDAY}, [manual]) == []


def test_stored_lesson_wins_over_template():
    templates = [SlotTemplate(0, time(14, 0), time(15, 0), 1)]
    stored = LessonInfo(9, dt(MONDAY, 14, 0), dt(MONDAY, 15, 0), 3, "Старое", "template", True)
    (only,) = build_occurrences(MONDAY, MONDAY, templates, set(), [stored])
    assert only.cancelled and only.capacity == 3 and only.lesson_id == 9


def test_orphan_stored_lesson_stays_visible():
    # Шаблон удалили, но на занятие уже есть записи: оно не должно пропасть.
    stored = LessonInfo(9, dt(MONDAY, 14, 0), dt(MONDAY, 15, 0), 1, None, "template", False)
    (only,) = build_occurrences(MONDAY, MONDAY, [], set(), [stored])
    assert only.lesson_id == 9


def test_manual_lesson_is_added_and_sorted():
    templates = [SlotTemplate(0, time(16, 0), time(17, 0), 1)]
    manual = LessonInfo(5, dt(MONDAY, 10, 0), dt(MONDAY, 10, 45), 1, "Допзанятие", "manual", False)
    result = build_occurrences(MONDAY, MONDAY, templates, set(), [manual])
    assert [o.start.hour for o in result] == [10, 16]


def test_templates_validation():
    ok = [SlotTemplate(0, time(14, 0), time(15, 0), 1), SlotTemplate(0, time(15, 0), time(16, 0), 2)]
    assert validate_templates(ok) is None
    assert validate_templates([SlotTemplate(0, time(15, 0), time(14, 0), 1)]) == "Invalid slot"
    assert validate_templates([SlotTemplate(0, time(14, 0), time(15, 0), 0)]) == "Invalid slot"
    assert validate_templates([SlotTemplate(0, time(14, 0), time(15, 0), 31)]) == "Invalid slot"
    assert validate_templates([SlotTemplate(7, time(14, 0), time(15, 0), 1)]) == "Invalid slot"
    overlap = [SlotTemplate(1, time(14, 0), time(15, 30), 1), SlotTemplate(1, time(15, 0), time(16, 0), 1)]
    assert validate_templates(overlap) == "Slots overlap"


def test_overlap_and_seats():
    assert intervals_overlap(dt(MONDAY, 14), dt(MONDAY, 15), dt(MONDAY, 14, 30), dt(MONDAY, 16))
    assert not intervals_overlap(dt(MONDAY, 14), dt(MONDAY, 15), dt(MONDAY, 15), dt(MONDAY, 16))
    assert seats_left(3, 1) == 2 and seats_left(1, 2) == 0


def test_status_transitions():
    now = dt(MONDAY, 12)
    past, future = dt(MONDAY, 10), dt(TUESDAY, 10)
    assert can_change_status("staff", "pending", "confirmed", future, now)
    assert not can_change_status("staff", "declined", "confirmed", future, now)
    assert can_change_status("staff", "confirmed", "completed", past, now)
    assert not can_change_status("staff", "confirmed", "completed", future, now)
    assert can_change_status("parent", "confirmed", "cancelled", future, now)
    assert not can_change_status("parent", "pending", "confirmed", future, now)


def test_child_name_split():
    assert split_child_name("Маша") == ("Маша", None)
    assert split_child_name("  Маша  Иванова Петровна ") == ("Маша", "Иванова Петровна")


# --- коды подтверждения (Redis подменён словарём) ---


class FakeRedis:
    def __init__(self):
        self.data: dict[str, str] = {}
        self.ttls: dict[str, int] = {}

    async def set(self, key, value, ex=None, nx=False):
        if nx and key in self.data:
            return None
        self.data[key] = value
        self.ttls[key] = ex or 0
        return True

    async def get(self, key):
        return self.data.get(key)

    async def delete(self, key):
        self.data.pop(key, None)

    async def incr(self, key):
        self.data[key] = str(int(self.data.get(key, "0")) + 1)
        return int(self.data[key])

    async def expire(self, key, seconds):
        self.ttls[key] = seconds

    async def ttl(self, key):
        return self.ttls.get(key, -1)


def run(coro):
    return asyncio.run(coro)


def test_code_roundtrip_and_single_use():
    async def scenario():
        service = VerificationService(FakeRedis(), "secret")
        code = await service.start("register", "a@b.co", {"name": "Аня"})
        assert len(code) == 6 and code.isdigit()
        assert await service.verify("register", "a@b.co", "000000" if code != "000000" else "111111") is None
        assert await service.verify("register", "a@b.co", code) == {"name": "Аня"}
        assert await service.verify("register", "a@b.co", code) is None

    run(scenario())


def test_code_is_bound_to_purpose_and_subject():
    async def scenario():
        service = VerificationService(FakeRedis(), "secret")
        code = await service.start("register", "a@b.co", {})
        assert await service.verify("reset", "a@b.co", code) is None
        assert await service.verify("register", "other@b.co", code) is None

    run(scenario())


def test_attempts_are_limited():
    async def scenario():
        service = VerificationService(FakeRedis(), "secret")
        code = await service.start("register", "a@b.co", {})
        wrong = "000000" if code != "000000" else "111111"
        for _ in range(MAX_ATTEMPTS):
            assert await service.verify("register", "a@b.co", wrong) is None
        # После лимита ошибок даже верный код уже не работает.
        assert await service.verify("register", "a@b.co", code) is None

    run(scenario())


def test_resend_cooldown_and_hourly_limit():
    async def scenario():
        redis = FakeRedis()
        service = VerificationService(redis, "secret")
        await service.start("register", "a@b.co", {})
        try:
            await service.start("register", "a@b.co", {})
            raise AssertionError("cooldown expected")
        except CodeCooldown:
            pass

        redis.data.pop("verify_cd:register:a@b.co")
        redis.data["verify_hr:register:a@b.co"] = "5"
        try:
            await service.start("register", "a@b.co", {})
            raise AssertionError("hourly limit expected")
        except TooManyCodes:
            pass

    run(scenario())


def test_resend_keeps_payload_and_replaces_code():
    async def scenario():
        redis = FakeRedis()
        service = VerificationService(redis, "secret")
        assert await service.resend("register", "a@b.co") is None
        old = await service.start("register", "a@b.co", {"name": "Аня"})
        redis.data.pop("verify_cd:register:a@b.co")
        new = await service.resend("register", "a@b.co")
        assert new is not None
        if new != old:
            assert await service.verify("register", "a@b.co", old) is None
        assert await service.verify("register", "a@b.co", new) == {"name": "Аня"}

    run(scenario())


def test_template_valid_from_skips_past_days():
    from datetime import date, time

    from app.services.slots import SlotTemplate, build_occurrences

    template = SlotTemplate(0, time(10, 0), time(11, 0), 1, None, date(2026, 12, 14))
    result = build_occurrences(date(2026, 12, 1), date(2026, 12, 28), [template], set(), [])
    days = [o.start.date() for o in result]
    assert days == [date(2026, 12, 14), date(2026, 12, 21), date(2026, 12, 28)]


if __name__ == "__main__":
    tests = [fn for name, fn in sorted(globals().items()) if name.startswith("test_")]
    for fn in tests:
        fn()
        print("ok", fn.__name__)
    print(f"{len(tests)} passed")
