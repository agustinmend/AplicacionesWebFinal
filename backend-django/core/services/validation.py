from datetime import date
from decimal import Decimal, DecimalException, ROUND_HALF_UP

from .errors import ValidationError

CENT = Decimal("0.01")
MONEY_MAX = Decimal("9999999999.99")


def parse_decimal(value, field, minimum=Decimal("0")):
    try:
        if value is None or isinstance(value, bool):
            raise ValueError()
        number = Decimal(str(value))
        if not number.is_finite() or number < minimum or number > MONEY_MAX:
            raise ValueError()
        return number.quantize(CENT, rounding=ROUND_HALF_UP)
    except (DecimalException, ValueError, TypeError) as error:
        raise ValidationError("Importe inválido.", {field: "Introduce un importe decimal válido dentro del rango permitido."}) from error


def parse_id(value, field):
    try:
        if isinstance(value, bool) or str(value) != str(int(value)) or not 0 < int(value) < 2**63:
            raise ValueError()
        return int(value)
    except (ValueError, TypeError, OverflowError) as error:
        raise ValidationError("Identificador inválido.", {field: "Introduce un entero positivo."}) from error


def parse_date(value, field):
    try:
        parsed = date.fromisoformat(value)
        if parsed.isoformat() != value:
            raise ValueError()
        return parsed
    except (ValueError, TypeError) as error:
        raise ValidationError("Fecha inválida.", {field: "Usa el formato AAAA-MM-DD."}) from error


def pagination(page, limit, sort_by, sort_order, allowed):
    page, limit = parse_id(page, "page"), parse_id(limit, "limit")
    if page > 999999999 or limit > 100 or sort_by not in allowed or sort_order not in ("asc", "desc"):
        raise ValidationError("Paginación u ordenamiento inválidos.")
    return page, limit


def editable_fields(data, required, optional=()):
    if not isinstance(data, dict) or not required.issubset(data) or set(data) - required - set(optional):
        raise ValidationError("Envía únicamente los campos admitidos y completa los obligatorios.")
