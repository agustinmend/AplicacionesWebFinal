from decimal import Decimal

from ..auth import AuthError
from . import promotion_rules, promotions
from .errors import BusinessRuleError, ValidationError
from .validation import CENT, MONEY_MAX, parse_decimal, parse_id


def calculate_discount(data, subtotal, policy, authority):
    if not isinstance(data, dict):
        raise ValidationError("Envía una única modalidad de descuento.")
    mode = data.get("mode", "NONE")
    allowed = {"NONE": {"mode"}, "PROMOTION": {"mode", "promotion_id"}, "NEGOTIATED": {"mode", "amount", "reason"}}
    if not isinstance(mode, str) or mode not in allowed or set(data) - allowed[mode]:
        raise ValidationError("No se pueden combinar modalidades de descuento.", {"discount": "Usa NONE, PROMOTION o NEGOTIATED y solo sus campos."})
    if mode == "NONE":
        return None, Decimal("0.00"), None
    if authority not in ("STANDARD", "SPECIAL"):
        raise AuthError({"code": "FORBIDDEN", "description": "No tiene autorización para aplicar descuentos."}, 403)
    if mode == "PROMOTION":
        promotion = promotions.get_promotion(parse_id(data.get("promotion_id"), "promotion_id"), only_current=False)
        return promotion.id, promotion_rules.calculate_promotion_discount(promotion, subtotal), None
    amount = parse_decimal(data.get("amount"), "amount", minimum=CENT, maximum=MONEY_MAX)
    reason = data.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        raise ValidationError("El motivo del descuento es obligatorio.", {"reason": "Describe el descuento acordado."})
    if amount > subtotal:
        raise BusinessRuleError("El descuento no puede superar el subtotal.")
    if authority == "STANDARD" and (subtotal >= policy.receptionist_sale_limit or amount > policy.receptionist_max_discount):
        raise AuthError({"code": "FORBIDDEN", "description": "El descuento requiere un usuario con apply:special-discounts."}, 403)
    return None, amount, reason.strip()
