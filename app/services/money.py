from dataclasses import dataclass


@dataclass(frozen=True)
class Money:
    charged: int
    paid_total: int
    debt: int
    credit: int
    unpaid_count: int


def allocate(prices_in_order: list[int], paid_total: int) -> list[bool]:
    """Оплата идёт на самые ранние занятия по порядку. Не хватило на очередное: оно и все следующие не оплачены."""
    result: list[bool] = []
    remaining = paid_total
    enough = True

    for price in prices_in_order:
        if enough and remaining >= price:
            remaining -= price
            result.append(True)
        else:
            enough = False
            result.append(False)

    return result


def balance(past_prices: list[int], paid_total: int, past_paid_flags: list[bool]) -> Money:
    charged = sum(past_prices)

    return Money(
        charged=charged,
        paid_total=paid_total,
        debt=max(0, charged - paid_total),
        credit=max(0, paid_total - charged),
        unpaid_count=sum(1 for flag in past_paid_flags if not flag),
    )
