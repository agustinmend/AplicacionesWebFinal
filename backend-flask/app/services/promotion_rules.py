from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP

from .discount_strategies import DISCOUNT_STRATEGIES
from .errors import BusinessRuleError, ValidationError
from .validation import CENT, MONEY_MAX, parse_decimal


def current_time():
    return datetime.now(timezone.utc)


def is_current(promotion, current_at=None):
    if current_at is None:
        current_at = current_time()
    return promotion.is_active and promotion.starts_at <= current_at < promotion.ends_at


def calculate_promotion_discount(promotion, subtotal, current_at=None):
    if not is_current(promotion, current_at):
        raise BusinessRuleError("La promoción no está vigente.")
    return calculate_discount(subtotal, promotion.discount_type, promotion.discount_value)


def calculate_discount(subtotal, discount_type, discount_value):
    if not isinstance(discount_type, str) or discount_type not in DISCOUNT_STRATEGIES:
        raise BusinessRuleError("Tipo de descuento desconocido.")
    try:
        subtotal = parse_decimal(subtotal, "subtotal", minimum=Decimal("0"), maximum=MONEY_MAX)
        maximum = Decimal("100") if discount_type == "PERCENTAGE" else MONEY_MAX
        value = parse_decimal(discount_value, "discount_value", minimum=CENT, maximum=maximum)
    except ValidationError as error:
        raise BusinessRuleError(str(error), error.fields) from error
    discount = DISCOUNT_STRATEGIES[discount_type](subtotal, value)
    return min(discount, subtotal).quantize(CENT, rounding=ROUND_HALF_UP)
