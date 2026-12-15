from sqlalchemy import String, cast, or_
from sqlalchemy.orm import joinedload, selectinload

from ..extensions import db
from ..models.customer import Customer
from ..models.order import Order, OrderItem


def list_orders(search, customer_id, branch_id, status, order_type, origin, starts_at, ends_at, offset, limit, sort_by, sort_order):
    query = Order.query.join(Order.customer)
    for column, value in [(Order.customer_id, customer_id), (Order.branch_id, branch_id), (Order.status, status), (Order.order_type, order_type), (Order.origin, origin)]:
        if value is not None:
            query = query.filter(column == value)
    if starts_at is not None:
        query = query.filter(Order.created_at >= starts_at)
    if ends_at is not None:
        query = query.filter(Order.created_at < ends_at)
    if search:
        query = query.filter(or_(cast(Order.id, String).ilike(search, escape="\\"), Customer.full_name.ilike(search, escape="\\"), Customer.phone.ilike(search, escape="\\")))
    total = query.count()
    column = {"id": Order.id, "created_at": Order.created_at, "estimated_delivery_date": Order.estimated_delivery_date}[sort_by]
    query = query.order_by(column.desc().nullslast(), Order.id.desc()) if sort_order == "desc" else query.order_by(column.asc().nullslast(), Order.id)
    query = query.options(joinedload(Order.customer), joinedload(Order.branch), selectinload(Order.items))
    return query.offset(offset).limit(limit).all(), total


def get_order(order_id, lock=False):
    query = Order.query.filter_by(id=order_id)
    if lock:
        query = query.with_for_update()
    else:
        query = query.options(joinedload(Order.customer), joinedload(Order.branch), joinedload(Order.created_by), selectinload(Order.items).joinedload(OrderItem.product))
    return query.first()


def add_order(order):
    db.session.add(order)
    return order


def add_item(order, item):
    created = OrderItem(product_id=item.product_id, prescription_id=item.prescription_id, quantity=item.quantity, unit_price=item.unit_price, unit_cost=item.unit_cost)
    order.items.append(created)
    return created


