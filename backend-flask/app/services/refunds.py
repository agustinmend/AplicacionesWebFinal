from datetime import datetime, timezone

from ..extensions import db
from ..repositories import payments as payment_repository
from . import cancellations, orders, payments
from .errors import BusinessRuleError, ConflictError


def refund_summary(order_id):
    with db.session.begin():
        order = orders.get_order(order_id, lock=True)
        validate_refundable(order)
        summary = cancellations.refund_amounts(order)
    return order, summary


def register_refund(order_id, data):
    method, amount = payments.validate_component(data)
    with db.session.begin():
        order = orders.get_order(order_id, lock=True)
        validate_refundable(order)
        summary = cancellations.refund_amounts(order)
        if order.finances["paid_amount"] <= 0:
            raise BusinessRuleError("El pedido no tiene pagos recibidos para devolver.")
        if amount > summary["maximum_refundable"]:
            raise BusinessRuleError("El reembolso supera el máximo disponible.", {"amount": "Consulta el límite actualizado antes de devolver."})
        refund = payment_repository.add_refund(order.id, method, amount, datetime.now(timezone.utc))
        db.session.flush()
        orders.load_order_finances(order)
        orders.load_order_stock_balances(order)
        summary = cancellations.refund_amounts(order)
    return order, refund, summary


def validate_refundable(order):
    if order.status != "CANCELLED":
        raise ConflictError("Solo se admiten reembolsos de pedidos cancelados.")
