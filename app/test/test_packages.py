from app.services.package_rules import room_for_new, summarize


def test_balance_basic():
    b = summarize(8, 3, 2)
    assert (b.total, b.used, b.planned, b.left, b.overdrawn) == (8, 3, 2, 3, 0)


def test_balance_overdrawn():
    b = summarize(4, 3, 3)
    assert b.left == 0 and b.overdrawn == 2


def test_room_returns_after_cancel():
    assert room_for_new(8, 8) == 0
    assert room_for_new(8, 7) == 1
    assert room_for_new(8, 9) == 0


if __name__ == "__main__":
    tests = [fn for name, fn in sorted(globals().items()) if name.startswith("test_")]
    for fn in tests:
        fn()
        print("ok", fn.__name__)
    print(f"{len(tests)} passed")
