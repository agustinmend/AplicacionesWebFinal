from datetime import datetime, timezone

from ..extensions import db
from . import inventory, order_rules, orders
from .errors import BusinessRuleError, ConflictError, ValidationError


def deliver_order(order_id, data, user_id):
    if not isinstance(data, dict) or data:
        raise ValidationError("La entrega no admite estados, fechas ni importes enviados por el navegador.")
    with db.session.begin():
        order = orders.get_order(order_id, lock=True)
        if order.order_type == "CUSTOM" and order.status != "READY":
            raise ConflictError("El pedido personalizado debe estar listo para entregar.")
        if order.order_type == "DIRECT" and order.status not in ("REGISTERED", "CONFIRMED"):
            raise ConflictError("La venta directa no puede finalizarse desde este estado.")
        if order.finances["pending_amount"] > 0:
            raise BusinessRuleError("El pedido debe estar completamente pagado para su entrega.")
        states = inventory.lock_order_stock(order)
        consumptions = [{"order_item_id": item_id, "quantity": state["reserved"]} for item_id, state in states.items() if state["reserved"] > 0]
        inventory.consume_order_stock(consumptions, states, user_id)
        order_rules.transition(order, "DELIVERED")
        order.delivered_at = datetime.now(timezone.utc)
        db.session.flush()
        orders.load_order_stock_balances(order)
    return order
