from datetime import datetime, timezone
from decimal import Decimal

from ..extensions import db
from ..repositories import payments as payment_repository
from . import order_rules, orders
from .errors import BusinessRuleError, ConflictError, ValidationError
from .validation import CENT, MONEY_MAX, pagination, parse_decimal

PAYABLE_STATUSES = ("REGISTERED", "CONFIRMED", "IN_MANUFACTURING", "READY")


def list_payments(order_id, page="1", limit="20"):
    order = orders.get_order(order_id)
    page, limit = pagination(page, limit, "created_at", "desc", ("created_at",))
    items, total = payment_repository.list_payments(order.id, (page - 1) * limit, limit)
    return order, items, total, page, limit


def register_payments(order_id, data):
    if not isinstance(data, dict) or set(data) != {"payments"} or not isinstance(data["payments"], list) or not data["payments"]:
        raise ValidationError("Envía una lista no vacía de componentes de pago.", {"payments": "Introduce efectivo, QR o ambos."})
    components = [validate_component(component) for component in data["payments"]]
    amount = sum((value for _, value in components), Decimal("0.00"))
    with db.session.begin():
        order = orders.get_order(order_id, lock=True)
        if order.status not in PAYABLE_STATUSES:
            raise ConflictError("El estado del pedido no permite registrar pagos.")
        if amount > order.finances["pending_amount"]:
            raise BusinessRuleError("El pago supera el saldo pendiente.", {"amount": "Registra únicamente el importe aplicado al pedido."})
        created_at = datetime.now(timezone.utc)
        created = [payment_repository.add_payment(order.id, method, value, created_at) for method, value in components]
        db.session.flush()
        orders.load_order_finances(order)
        order_rules.update_confirmation(order, order.finances)
        db.session.flush()
    return order, created


def validate_component(component):
    if not isinstance(component, dict) or set(component) != {"payment_method", "amount"}:
        raise ValidationError("Cada componente admite únicamente método e importe.")
    method = component["payment_method"]
    if method not in ("CASH", "QR"):
        raise ValidationError("Método de pago inválido.", {"payment_method": "Usa CASH o QR."})
    amount = parse_decimal(component["amount"], "amount", minimum=CENT, maximum=MONEY_MAX)
    return method, amount
