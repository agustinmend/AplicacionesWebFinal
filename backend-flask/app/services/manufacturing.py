from decimal import Decimal

from ..extensions import db
from . import inventory, order_rules, orders, prescriptions
from .errors import BusinessRuleError, ConflictError, ValidationError
from .validation import MONEY_MAX, parse_decimal


def start_manufacturing(order_id, data, user_id):
    if not isinstance(data, dict) or set(data) - {"manufacturing_cost", "consumptions"} or "consumptions" not in data:
        raise ValidationError("Envía los consumos seleccionados y, si corresponde, el costo externo de fabricación.")
    with db.session.begin():
        order = orders.get_order(order_id, lock=True)
        if order.order_type != "CUSTOM" or order.status != "CONFIRMED":
            raise ConflictError("Solo un pedido personalizado confirmado puede iniciar fabricación.")
        if order.finances["net_paid_amount"] < order.finances["minimum_deposit"]:
            raise BusinessRuleError("El pedido no cumple el anticipo mínimo histórico.")
        states = inventory.lock_order_stock(order)
        for item in order.items:
            if item.quantity > 0 and item.product.requires_prescription:
                if item.prescription_id is None:
                    raise BusinessRuleError("El producto requiere una prescripción del cliente.")
                prescriptions.get_prescription_for_customer(item.prescription_id, order.customer_id)
        _update_cost(order, data)
        inventory.consume_order_stock(data["consumptions"], states, user_id)
        order_rules.transition(order, "IN_MANUFACTURING")
        db.session.flush()
        orders.load_order_stock_balances(order)
    return order


def complete_manufacturing(order_id, data):
    if not isinstance(data, dict) or set(data) - {"manufacturing_cost"}:
        raise ValidationError("Envía únicamente el costo real externo de fabricación cuando corresponda.")
    with db.session.begin():
        order = orders.get_order(order_id, lock=True)
        if order.order_type != "CUSTOM" or order.status != "IN_MANUFACTURING":
            raise ConflictError("Solo un pedido personalizado en fabricación puede marcarse listo.")
        _update_cost(order, data)
        order_rules.transition(order, "READY")
        db.session.flush()
        orders.load_order_stock_balances(order)
    return order


def _update_cost(order, data):
    if "manufacturing_cost" in data:
        order.manufacturing_cost = parse_decimal(data["manufacturing_cost"], "manufacturing_cost", minimum=Decimal("0"), maximum=MONEY_MAX)
