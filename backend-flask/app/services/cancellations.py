from decimal import Decimal, ROUND_HALF_UP

from ..extensions import db
from ..repositories import inventory_movements as movement_repository
from . import inventory, order_rules, orders
from .errors import ConflictError, ValidationError
from .validation import CENT

CANCELLABLE_STATUSES = ("REGISTERED", "CONFIRMED", "IN_MANUFACTURING", "READY")


def maximum_refundable(paid, consumed_cost, refunded):
    return max(Decimal("0.00"), paid - consumed_cost - refunded).quantize(CENT, rounding=ROUND_HALF_UP)


def refund_amounts(order):
    exits = movement_repository.list_order_exits(order.id)
    if any(not movement.from_reserved for movement in exits):
        raise ConflictError("Las salidas del pedido no identifican un consumo de sus reservas.")
    if exits and order.status in ("REGISTERED", "CONFIRMED"):
        raise ConflictError("El pedido conserva consumos incompatibles con su estado anterior a fabricación.")
    consumed = sum((movement.quantity * movement.unit_cost for movement in exits), Decimal("0.00"))
    consumed = consumed.quantize(CENT, rounding=ROUND_HALF_UP)
    paid = order.finances["paid_amount"]
    refunded = order.finances["refunded_amount"]
    return {"paid_amount": paid, "refunded_amount": refunded, "consumed_material_cost": consumed,
            "maximum_refundable": maximum_refundable(paid, consumed, refunded)}


def cancellation_preview(order_id):
    with db.session.begin():
        order = orders.get_order(order_id, lock=True)
        states = validate_cancellation(order)
        summary = refund_amounts(order)
    return order, summary, states


def cancel_order(order_id, data, user_id):
    if not isinstance(data, dict) or data:
        raise ValidationError("La cancelación no admite campos adicionales.")
    if user_id is None:
        raise ValidationError("No existe la identidad responsable de la liberación.")
    with db.session.begin():
        order = orders.get_order(order_id, lock=True)
        states = validate_cancellation(order)
        summary = refund_amounts(order)
        inventory.release_order_stock(states, user_id)
        order_rules.transition(order, "CANCELLED")
        db.session.flush()
        orders.load_order_stock_balances(order)
        orders.load_order_finances(order)
    return order, summary


def validate_cancellation(order):
    if order.status not in CANCELLABLE_STATUSES:
        raise ConflictError("Solo se pueden cancelar pedidos registrados, confirmados, en fabricación o listos.")
    if movement_repository.has_reserved_adjustments(order.id):
        raise ConflictError("Existen ajustes de reservas cuya clasificación no admite el flujo de inventario actual.")
    return inventory.lock_order_stock(order)
