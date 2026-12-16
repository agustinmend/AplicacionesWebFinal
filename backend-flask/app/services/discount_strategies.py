from decimal import Decimal


def percentage_discount(subtotal, value):
    return subtotal * value / Decimal("100")


def fixed_discount(subtotal, value):
    return value


DISCOUNT_STRATEGIES = {
    "PERCENTAGE": percentage_discount,
    "FIXED": fixed_discount,
}
