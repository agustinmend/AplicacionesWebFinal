from datetime import datetime, timezone
from decimal import Decimal

from ..repositories import promotions as promotion_repository
from ..repositories import users as user_repository
from . import promotion_rules
from .errors import NotFoundError, ValidationError
from .validation import CENT, MONEY_MAX, pagination, parse_decimal, search_pattern

PROMOTION_FIELDS = ("name", "description", "discount_type", "discount_value", "starts_at", "ends_at", "is_active")


def list_promotions(search="", page="1", limit="20", sort_by="name", sort_order="asc", discount_type=None, is_active=None, is_current=None, only_current=True, current_at=None):
    page, limit = pagination(page, limit, sort_by, sort_order, ("name", "starts_at", "ends_at"))
    if discount_type not in (None, "", "PERCENTAGE", "FIXED"):
        raise ValidationError("Tipo de descuento inválido.", {"discount_type": "Usa PERCENTAGE o FIXED."})
    active = _query_boolean(is_active, "is_active")
    current = _query_boolean(is_current, "is_current")
    if only_current:
        current = True
    if current_at is None:
        current_at = promotion_rules.current_time()
    promotions, total = promotion_repository.list_promotions(search_pattern(search), discount_type, active, current, current_at, (page - 1) * limit, limit, sort_by, sort_order)
    return promotions, total, page, limit


def get_promotion(promotion_id, only_current=True, current_at=None):
    if promotion_id < 1 or promotion_id > 2**63 - 1:
        raise NotFoundError("Promoción no encontrada.")
    promotion = promotion_repository.get_promotion(promotion_id)
    if promotion is None or (only_current and not promotion_rules.is_current(promotion, current_at)):
        raise NotFoundError("Promoción no encontrada.")
    return promotion


def create_promotion(data, user_id):
    values = _validate_promotion(data)
    if user_id is None or user_repository.get_user(user_id) is None:
        raise ValidationError("No existe la identidad responsable del registro.")
    return promotion_repository.create_promotion(values, user_id)


def update_promotion(promotion_id, data):
    promotion = get_promotion(promotion_id, only_current=False)
    values = _validate_promotion(data, promotion)
    promotion.name = values["name"]
    promotion.description = values["description"]
    promotion.discount_type = values["discount_type"]
    promotion.discount_value = values["discount_value"]
    promotion.starts_at = values["starts_at"]
    promotion.ends_at = values["ends_at"]
    promotion.is_active = values["is_active"]
    return promotion_repository.save_promotion(promotion)


def update_status(promotion_id, data):
    if not isinstance(data, dict) or set(data) != {"is_active"} or not isinstance(data["is_active"], bool):
        raise ValidationError("Envía únicamente el nuevo estado.", {"is_active": "Envía true o false como booleano."})
    promotion = get_promotion(promotion_id, only_current=False)
    promotion.is_active = data["is_active"]
    return promotion_repository.save_promotion(promotion)


def _validate_promotion(data, promotion=None):
    if not isinstance(data, dict):
        raise ValidationError("Envía un objeto con los datos de la promoción.")
    unknown = set(data) - set(PROMOTION_FIELDS)
    if unknown:
        raise ValidationError("Campos no editables.", {field: "Este campo no se puede modificar." for field in unknown})
    values = {field: data.get(field, getattr(promotion, field) if promotion is not None else None) for field in PROMOTION_FIELDS}
    name = values["name"]
    if not isinstance(name, str) or not name.strip() or len(name.strip()) > 150:
        raise ValidationError("Nombre inválido.", {"name": "Introduce un nombre de hasta 150 caracteres."})
    values["name"] = name.strip()
    description = values["description"]
    if description is not None and not isinstance(description, str):
        raise ValidationError("Descripción inválida.", {"description": "Introduce texto o null."})
    values["description"] = description.strip() or None if description is not None else None
    if values["discount_type"] not in ("PERCENTAGE", "FIXED"):
        raise ValidationError("Tipo de descuento inválido.", {"discount_type": "Usa PERCENTAGE o FIXED."})
    maximum = Decimal("100") if values["discount_type"] == "PERCENTAGE" else MONEY_MAX
    values["discount_value"] = parse_decimal(values["discount_value"], "discount_value", minimum=CENT, maximum=maximum)
    for field in ("starts_at", "ends_at"):
        values[field] = _parse_datetime(values[field], field)
    if values["ends_at"] <= values["starts_at"]:
        raise ValidationError("Período inválido.", {"ends_at": "La fecha final debe ser posterior al inicio."})
    if promotion is None and "is_active" not in data:
        values["is_active"] = True
    if not isinstance(values["is_active"], bool):
        raise ValidationError("Indicador inválido.", {"is_active": "Envía true o false como booleano."})
    return values


def _parse_datetime(value, field):
    try:
        if isinstance(value, str):
            value = datetime.fromisoformat(value)
        if not isinstance(value, datetime) or value.tzinfo is None or value.utcoffset() is None:
            raise ValueError()
        return value.astimezone(timezone.utc)
    except (ValueError, TypeError, OverflowError) as error:
        raise ValidationError("Fecha inválida.", {field: "Usa una fecha ISO 8601 con zona horaria."}) from error


def _query_boolean(value, field):
    if value not in (None, "", "true", "false"):
        raise ValidationError("Filtro inválido.", {field: "Usa true o false."})
    return None if value in (None, "") else value == "true"
