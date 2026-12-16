from sqlalchemy import case, func

from ..extensions import db
from ..models.payment import Payment


def get_totals(order_ids):
    if not order_ids:
        return {}
    rows = db.session.query(
        Payment.order_id,
        func.sum(case((Payment.transaction_type == "PAYMENT", Payment.amount), else_=0)),
        func.sum(case((Payment.transaction_type == "REFUND", Payment.amount), else_=0)),
    ).filter(Payment.order_id.in_(order_ids)).group_by(Payment.order_id).all()
    return {order_id: (paid, refunded) for order_id, paid, refunded in rows}


def list_payments(order_id, offset, limit):
    query = Payment.query.filter_by(order_id=order_id)
    total = query.count()
    return query.order_by(Payment.created_at.desc(), Payment.id.desc()).offset(offset).limit(limit).all(), total


def add_payment(order_id, method, amount, created_at):
    payment = Payment(order_id=order_id, transaction_type="PAYMENT", payment_method=method, amount=amount, created_at=created_at)
    db.session.add(payment)
    return payment


def add_refund(order_id, method, amount, created_at):
    payment = Payment(order_id=order_id, transaction_type="REFUND", payment_method=method, amount=amount, created_at=created_at)
    db.session.add(payment)
    return payment
