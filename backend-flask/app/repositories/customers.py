from sqlalchemy import func, insert, or_, select, update

from app.extensions import db
from app.models.customer import Customer

CUSTOMER_COLUMNS = (Customer.id, Customer.full_name, Customer.phone, Customer.email, Customer.created_at)


def create_customer(values):
    return db.session.execute(insert(Customer).values(**values).returning(*CUSTOMER_COLUMNS)).one()


def get_customer(customer_id):
    return db.session.execute(select(*CUSTOMER_COLUMNS).where(Customer.id == customer_id)).one_or_none()


def update_customer(customer_id, values):
    statement = update(Customer).where(Customer.id == customer_id).values(**values).returning(*CUSTOMER_COLUMNS)
    return db.session.execute(statement).one_or_none()


def list_customers(search, page, limit, sort_by, sort_order):
    filters = []
    if search:
        escaped = search.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        pattern = f"%{escaped}%"
        filters.append(or_(Customer.full_name.ilike(pattern, escape="\\"), Customer.phone.ilike(pattern, escape="\\")))
    total = db.session.scalar(select(func.count()).select_from(Customer).where(*filters))
    column = getattr(Customer, sort_by)
    ordering = [column.asc() if sort_order == "asc" else column.desc()]
    if sort_by != "id":
        ordering.append(Customer.id.asc() if sort_order == "asc" else Customer.id.desc())
    statement = select(*CUSTOMER_COLUMNS).where(*filters).order_by(*ordering).offset((page - 1) * limit).limit(limit)
    return db.session.execute(statement).all(), total
