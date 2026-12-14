from datetime import datetime, timezone
from decimal import Decimal

from ..repositories import commercial_policies as policy_repository
from .errors import NotFoundError, ValidationError
from .validation import MONEY_MAX, parse_decimal

POLICY_FIELDS = ("default_markup_percentage", "receptionist_sale_limit", "receptionist_max_discount", "minimum_deposit_percentage")


def get_policy():
    policy = policy_repository.get_policy()
    if policy is None:
        raise NotFoundError("No existe la configuración comercial. Ejecuta las migraciones.")
    return policy


def update_policy(data, user_id):
    if not isinstance(data, dict):
        raise ValidationError("Envía los cuatro parámetros comerciales.")
    unknown = set(data) - set(POLICY_FIELDS)
    if unknown:
        raise ValidationError("Campos no editables.", {field: "Este campo no se puede modificar." for field in unknown})
    markup = parse_decimal(data.get("default_markup_percentage"), "default_markup_percentage", minimum=Decimal("0"), maximum=Decimal("999999.99"))
    sale_limit = parse_decimal(data.get("receptionist_sale_limit"), "receptionist_sale_limit", minimum=Decimal("0.01"), maximum=MONEY_MAX)
    max_discount = parse_decimal(data.get("receptionist_max_discount"), "receptionist_max_discount", minimum=Decimal("0"), maximum=MONEY_MAX)
    deposit = parse_decimal(data.get("minimum_deposit_percentage"), "minimum_deposit_percentage", minimum=Decimal("0.01"), maximum=Decimal("100"))
    if user_id is None:
        raise ValidationError("No se pudo identificar al responsable.")
    policy = get_policy()
    policy.default_markup_percentage = markup
    policy.receptionist_sale_limit = sale_limit
    policy.receptionist_max_discount = max_discount
    policy.minimum_deposit_percentage = deposit
    policy.updated_by_id = user_id
    policy.updated_at = datetime.now(timezone.utc)
    return policy_repository.save_policy(policy)
