from sqlalchemy import or_

from ..extensions import db
from ..models.customer import Customer


def list_customers(search=None, offset=0, limit=20, sort_by="full_name", sort_order="asc"):
    query = Customer.query
    if search:
        query = query.filter(or_(
            Customer.full_name.ilike(search, escape="\\"),
            Customer.phone.ilike(search, escape="\\"),
        ))

    total = query.count()
    columns = {"id": Customer.id, "full_name": Customer.full_name, "created_at": Customer.created_at}
    column = columns[sort_by]
    if sort_order == "desc":
        query = query.order_by(column.desc(), Customer.id.desc())
    else:
        query = query.order_by(column, Customer.id)
    customers = query.offset(offset).limit(limit).all()
    return customers, total


def get_customer(customer_id):
    return db.session.get(Customer, customer_id)


def create_customer(full_name, phone, email=None):
    customer = Customer(full_name=full_name, phone=phone, email=email)
    db.session.add(customer)
    db.session.commit()
    return customer


def save_customer(customer):
    db.session.commit()
    return customer
