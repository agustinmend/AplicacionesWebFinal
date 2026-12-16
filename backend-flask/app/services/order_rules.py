from decimal import Decimal, ROUND_HALF_UP

from .errors import BusinessRuleError, ConflictError
from .validation import CENT

TRANSITIONS = {
    "PENDING_REVIEW": ("REGISTERED", "REJECTED"),
    "REGISTERED": ("CONFIRMED", "DELIVERED", "CANCELLED"),
    "CONFIRMED": ("REGISTERED", "IN_MANUFACTURING", "DELIVERED", "CANCELLED"),
    "IN_MANUFACTURING": ("READY", "CANCELLED"),
    "READY": ("DELIVERED", "CANCELLED"),
}


def amounts(order):
    subtotal = sum((item.quantity * item.unit_price for item in order.items if item.quantity > 0), Decimal("0.00"))
    total = subtotal - order.discount_amount
    deposit = (total * order.minimum_deposit_percentage / Decimal("100")).quantize(CENT, rounding=ROUND_HALF_UP)
    return subtotal, total, deposit


def financial_amounts(order, paid=Decimal("0.00"), refunded=Decimal("0.00")):
    subtotal, total, deposit = amounts(order)
    net_paid = paid - refunded
    percentage = (net_paid * Decimal("100") / total).quantize(CENT, rounding=ROUND_HALF_UP) if total else Decimal("100.00")
    pending = Decimal("0.00") if order.status in ("CANCELLED", "REJECTED") else max(Decimal("0.00"), total - net_paid)
    return {"subtotal": subtotal, "total": total, "minimum_deposit": deposit, "paid_amount": paid, "refunded_amount": refunded,
            "net_paid_amount": net_paid, "pending_amount": pending, "paid_percentage": percentage}


def transition(order, status):
    if status == order.status:
        return
    if status not in TRANSITIONS.get(order.status, ()):
        raise ConflictError("La transición no está permitida para el estado del pedido.")
    order.status = status


def update_confirmation(order, finances):
    if order.status in ("REGISTERED", "CONFIRMED"):
        transition(order, "CONFIRMED" if finances["net_paid_amount"] >= finances["minimum_deposit"] else "REGISTERED")


def validate_order_total(finances):
    if finances["total"] < finances["net_paid_amount"]:
        raise BusinessRuleError("El total no puede quedar por debajo del importe neto pagado.")
