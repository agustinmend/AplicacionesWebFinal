from decimal import Decimal


def percentage_price(cost, value):
    return cost * (Decimal("1") + value / Decimal("100"))


def fixed_profit_price(cost, value):
    return cost + value


def manual_price(cost, value):
    return value


PRICE_STRATEGIES = {
    "percentage": percentage_price,
    "fixed_profit": fixed_profit_price,
    "manual": manual_price,
}
