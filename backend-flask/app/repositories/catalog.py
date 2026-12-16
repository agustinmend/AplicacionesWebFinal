from sqlalchemy import or_
from sqlalchemy.orm import joinedload

from ..models.inventory import Inventory
from ..models.product import Product


def list_products(search, category_id, characteristics, offset, limit, sort_by, sort_order):
    query = Product.query.filter_by(is_active=True).options(joinedload(Product.category))
    if category_id is not None:
        query = query.filter_by(category_id=category_id)
    if search:
        query = query.filter(or_(*(column.ilike(search, escape="\\") for column in
                                  (Product.name, Product.brand, Product.material, Product.description))))
    for field, pattern in characteristics.items():
        if pattern:
            query = query.filter(getattr(Product, field).ilike(pattern, escape="\\"))
    total = query.count()
    column = {"name": Product.name, "sale_price": Product.sale_price}[sort_by]
    query = query.order_by(column.desc(), Product.id.desc()) if sort_order == "desc" else query.order_by(column, Product.id)
    return query.offset(offset).limit(limit).all(), total


def availability(product_ids, branch_id=None):
    query = Inventory.query.filter(Inventory.product_id.in_(product_ids))
    if branch_id is not None:
        query = query.filter_by(branch_id=branch_id)
    return query.all()
