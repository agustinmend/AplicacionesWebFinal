from decimal import Decimal, DecimalException, ROUND_HALF_UP
from urllib.parse import urlsplit

from .errors import ValidationError

MONEY_MAX = Decimal("9999999999.99")
CENT = Decimal("0.01")


def parse_decimal(value, field, minimum=None, maximum=None, round_value=True):
    try:
        if isinstance(value, bool) or value is None:
            raise ValueError()
        number = Decimal(str(value))
        if not number.is_finite():
            raise ValueError()
        if minimum is not None and number < minimum:
            raise ValueError()
        if maximum is not None and number > maximum:
            raise ValueError()
        if round_value:
            number = number.quantize(CENT, rounding=ROUND_HALF_UP)
        return number
    except (DecimalException, ValueError, TypeError) as error:
        message = "Introduce un valor decimal válido dentro del rango permitido."
        raise ValidationError(message, {field: message}) from error


def parse_id(value, field):
    try:
        if isinstance(value, bool) or str(value).strip() != str(int(value)):
            raise ValueError()
        number = int(value)
        if number < 1 or number > 2**63 - 1:
            raise ValueError()
        return number
    except (ValueError, TypeError, OverflowError) as error:
        raise ValidationError("Identificador inválido.", {field: "Introduce un identificador entero positivo."}) from error


def pagination(page, limit, sort_by, sort_order, allowed_fields):
    page = parse_id(page, "page")
    limit = parse_id(limit, "limit")
    if page > 999999999:
        raise ValidationError("Página inválida.", {"page": "Usa como máximo nueve dígitos."})
    if limit > 100:
        raise ValidationError("El tamaño máximo de página es 100.", {"limit": "El tamaño máximo de página es 100."})
    if sort_by not in allowed_fields:
        raise ValidationError("Campo de ordenamiento inválido.", {"sort_by": "Campo de ordenamiento no permitido."})
    if sort_order not in ("asc", "desc"):
        raise ValidationError("Dirección inválida.", {"sort_order": "Usa asc o desc."})
    return page, limit


def search_pattern(value):
    value = value.strip()
    if value:
        value = value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        return f"%{value}%"
    return None


def valid_image_url(value):
    try:
        parts = urlsplit(value)
        if parts.scheme not in ("https", "http") or not parts.hostname:
            return False
        if parts.username or parts.password:
            return False
        if parts.port is not None and not 0 < parts.port < 65536:
            return False
        return not any(character.isspace() for character in value)
    except ValueError:
        return False
