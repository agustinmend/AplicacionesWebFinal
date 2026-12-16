from sqlalchemy.orm import joinedload

from ..models.customer import Customer
from ..models.order import Order, OrderItem
from ..models.prescription import Prescription
from ..models.user import User


def customer_by_subject(auth0_sub):
    return Customer.query.join(User, Customer.user_id == User.id).filter(User.auth0_sub == auth0_sub).first()


def prescriptions_for_customer(customer_id, prescription_ids):
    return Prescription.query.filter(Prescription.customer_id == customer_id, Prescription.id.in_(prescription_ids)).all()


def related_orders(customer_id, prescription_ids):
    return (OrderItem.query.with_entities(OrderItem.prescription_id, Order.id).join(Order)
            .filter(Order.customer_id == customer_id, OrderItem.prescription_id.in_(prescription_ids), OrderItem.quantity > 0)
            .distinct().order_by(Order.id.desc()).all())


def get_order(customer_id, order_id):
    return (Order.query.filter_by(customer_id=customer_id, id=order_id)
            .options(joinedload(Order.branch), joinedload(Order.items).joinedload(OrderItem.product)).first())
