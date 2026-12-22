from app.services.money import allocate, balance


def test_allocate_in_order():
    assert allocate([1000, 1000, 1000], 2000) == [True, True, False]
    assert allocate([1000, 1000], 1500) == [True, False]
    assert allocate([1000, 500], 900) == [False, False]
    assert allocate([], 500) == []
    assert allocate([0, 1000], 0) == [True, False]


def test_balance():
    money = balance([1000, 1000], 1000, [True, False])
    assert (money.charged, money.debt, money.credit, money.unpaid_count) == (2000, 1000, 0, 1)

    money = balance([1000], 3000, [True])
    assert (money.debt, money.credit) == (0, 2000)


if __name__ == "__main__":
    test_allocate_in_order()
    test_balance()
    print("ok")
