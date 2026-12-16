from ..auth import AuthError
from ..extensions import db
from ..repositories import orders as order_repository
from ..repositories import portal as portal_repository
from . import orders, prescriptions
from .errors import NotFoundError, ValidationError
from .validation import parse_id


def authenticated_customer(auth0_sub):
    customer = portal_repository.customer_by_subject(auth0_sub)
    if customer is None:
        raise AuthError({"code": "customer_not_linked", "description": "Tu cuenta no tiene un cliente asociado. Contacta con la óptica."}, 403)
    return customer


def load_related_orders(customer_id, items):
    grouped = {item.id: [] for item in items}
    for prescription_id, order_id in portal_repository.related_orders(customer_id, list(grouped)):
        grouped[prescription_id].append(order_id)
    for item in items:
        item.own_order_ids = grouped[item.id]
    return items


def own_prescription(customer_id, prescription_id):
    items = portal_repository.prescriptions_for_customer(customer_id, [parse_id(prescription_id, "prescription_id")])
    if not items:
        raise NotFoundError("Prescripción no encontrada.")
    return load_related_orders(customer_id, items)[0]


def list_prescriptions(auth0_sub, **params):
    customer = authenticated_customer(auth0_sub)
    items, total, page, limit = prescriptions.list_prescriptions(customer_id=customer.id, **params)
    return load_related_orders(customer.id, items), total, page, limit


def get_prescription(auth0_sub, prescription_id):
    return own_prescription(authenticated_customer(auth0_sub).id, prescription_id)


def list_orders(auth0_sub, **params):
    customer = authenticated_customer(auth0_sub)
    return orders.list_orders(customer_id=customer.id, **params)


def get_order(auth0_sub, order_id):
    customer = authenticated_customer(auth0_sub)
    order = portal_repository.get_order(customer.id, parse_id(order_id, "order_id"))
    if order is None:
        raise NotFoundError("Pedido no encontrado.")
    return load_order_details(order, customer.id)


def load_order_details(order, customer_id):
    orders.load_order_finances(order)
    selected = {item.prescription_id for item in order.items if item.quantity > 0 and item.prescription_id is not None}
    items = portal_repository.prescriptions_for_customer(customer_id, list(selected))
    order.own_prescriptions = {item.id: item for item in load_related_orders(customer_id, items)}
    return order


def create_order(auth0_sub, data):
    if not isinstance(data, dict) or set(data) - {"branch_id", "items"}:
        raise ValidationError("Envía únicamente sucursal y productos; la identidad y los importes los determina la óptica.")
    with db.session.begin():
        customer = authenticated_customer(auth0_sub)
        rows = data.get("items")
        if isinstance(rows, list):
            for row in rows:
                if isinstance(row, dict) and row.get("prescription_id") not in (None, ""):
                    own_prescription(customer.id, row["prescription_id"])
        order, _ = orders._prepare({**data, "customer_id": customer.id}, customer.user_id, None)
        order.origin = "ONLINE"
        order.status = "PENDING_REVIEW"
        order_repository.add_order(order)
        db.session.flush()
        load_order_details(order, customer.id)
    return order
