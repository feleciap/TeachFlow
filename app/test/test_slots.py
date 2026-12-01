"""Проверки логики расписания. Запуск из корня репозитория:
    python3 -m app.test.test_slots
"""

from datetime import date, datetime, time

from app.services.slots import (
    can_change_status,
    free_slots_for_range,
    generate_day_slots,
    windows_overlap,
)

MONDAY = date(2026, 12, 7)
TUESDAY = date(2026, 12, 8)


def test_slots_fit_whole_lesson_inside_window():
    slots = generate_day_slots(MONDAY, [(time(15, 0), time(17, 30))], 60)
    assert slots == [datetime(2026, 12, 7, 15, 0), datetime(2026, 12, 7, 16, 0)]


def test_two_windows_are_merged_and_sorted():
    slots = generate_day_slots(
        MONDAY, [(time(16, 0), time(18, 0)), (time(10, 0), time(11, 0))], 60
    )
    assert [s.hour for s in slots] == [10, 16, 17]


def test_no_window_no_slots():
    assert generate_day_slots(MONDAY, [], 60) == []


def test_busy_and_past_slots_are_removed():
    now = datetime(2026, 12, 7, 15, 30)
    busy = {datetime(2026, 12, 7, 17, 0)}
    result = free_slots_for_range(
        MONDAY, TUESDAY, {0: [(time(15, 0), time(19, 0))]}, 60, busy, now
    )
    # 15:00 уже прошло, 17:00 занято, вторник без окон.
    assert result == {
        MONDAY: [datetime(2026, 12, 7, 16, 0), datetime(2026, 12, 7, 18, 0)]
    }


def test_day_without_free_slots_is_absent():
    now = datetime(2026, 12, 1, 0, 0)
    busy = {datetime(2026, 12, 7, 15, 0)}
    result = free_slots_for_range(
        MONDAY, MONDAY, {0: [(time(15, 0), time(16, 0))]}, 60, busy, now
    )
    assert result == {}


def test_overlapping_windows_detected():
    assert windows_overlap([(time(10, 0), time(12, 0)), (time(11, 0), time(13, 0))])
    assert not windows_overlap([(time(10, 0), time(12, 0)), (time(12, 0), time(13, 0))])


def test_status_transitions():
    now = datetime(2026, 12, 7, 12, 0)
    past = datetime(2026, 12, 7, 10, 0)
    future = datetime(2026, 12, 8, 10, 0)

    assert can_change_status("teacher", "pending", "confirmed", future, now)
    assert can_change_status("teacher", "pending", "declined", future, now)
    assert not can_change_status("teacher", "declined", "confirmed", future, now)
    assert can_change_status("teacher", "confirmed", "completed", past, now)
    assert not can_change_status("teacher", "confirmed", "completed", future, now)

    assert can_change_status("client", "pending", "cancelled", future, now)
    assert can_change_status("client", "confirmed", "cancelled", future, now)
    assert not can_change_status("client", "pending", "confirmed", future, now)
    assert not can_change_status("client", "cancelled", "pending", future, now)


if __name__ == "__main__":
    tests = [fn for name, fn in sorted(globals().items()) if name.startswith("test_")]
    for fn in tests:
        fn()
        print("ok", fn.__name__)
    print(f"{len(tests)} passed")
