from decimal import Decimal, DecimalException, ROUND_HALF_UP

from . import commercial_policies as policy_service
from .errors import BusinessRuleError, ValidationError
from .price_strategies import PRICE_STRATEGIES, percentage_price
from .validation import CENT, MONEY_MAX, parse_decimal


def calculate_price(data):
    if not isinstance(data, dict):
        raise ValidationError("Envía costo, modalidad y valor.")
    if set(data) - {"cost", "mode", "value"}:
        raise ValidationError("Solo se admiten cost, mode y value.")
    mode = data.get("mode")
    if not isinstance(mode, str) or mode not in PRICE_STRATEGIES:
        raise BusinessRuleError("Modalidad de precio desconocida.", {"mode": "Usa percentage, fixed_profit o manual."})
    try:
        cost = parse_decimal(data.get("cost"), "cost", minimum=Decimal("0"), maximum=MONEY_MAX)
        policy = policy_service.get_policy()
        value = data.get("value")
        if mode == "percentage" and value in (None, ""):
            value = policy.default_markup_percentage
        value = parse_decimal(value, "value", round_value=False)
        calculated = PRICE_STRATEGIES[mode](cost, value)
        if calculated < 0:
            raise BusinessRuleError("El precio de venta no puede ser negativo.", {"value": "El resultado no puede ser negativo."})
        sale_price = calculated.quantize(CENT, rounding=ROUND_HALF_UP)
        suggested_price = percentage_price(cost, policy.default_markup_percentage).quantize(CENT, rounding=ROUND_HALF_UP)
        if sale_price < 0 or sale_price > MONEY_MAX:
            raise BusinessRuleError("El precio debe ser no negativo y caber en DECIMAL(12,2).", {"value": "El resultado está fuera del rango permitido."})
    except ValidationError as error:
        raise BusinessRuleError(str(error), error.fields) from error
    except DecimalException as error:
        raise BusinessRuleError("No se puede representar el resultado monetario.", {"value": "Introduce un valor válido."}) from error
    return {
        "cost": cost,
        "suggested_price": suggested_price,
        "sale_price": sale_price,
        "estimated_profit": sale_price - cost,
        "below_cost": sale_price < cost,
    }
