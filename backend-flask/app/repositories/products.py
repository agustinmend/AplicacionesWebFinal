from sqlalchemy import or_
from sqlalchemy.orm import joinedload

from ..extensions import db
from ..models.product import Product


def list_products(search, category_id, is_active, offset, limit, sort_by, sort_order, tracks_stock=None):
    query = Product.query.options(joinedload(Product.category))
    if search:
        query = query.filter(or_(Product.name.ilike(search, escape="\\"), Product.brand.ilike(search, escape="\\"), Product.material.ilike(search, escape="\\")))
    if category_id is not None:
        query = query.filter_by(category_id=category_id)
    if is_active is not None:
        query = query.filter_by(is_active=is_active)
    if tracks_stock is not None:
        query = query.filter_by(tracks_stock=tracks_stock)
    total = query.count()
    column = {"name": Product.name, "sale_price": Product.sale_price, "updated_at": Product.updated_at}[sort_by]
    if sort_order == "desc":
        query = query.order_by(column.desc(), Product.id.desc())
    else:
        query = query.order_by(column, Product.id)
    return query.offset(offset).limit(limit).all(), total


def get_product(product_id):
    return Product.query.options(joinedload(Product.category)).filter_by(id=product_id).first()


def get_product_for_inventory(product_id):
    return Product.query.filter_by(id=product_id).with_for_update(read=True).first()


def create_product(values):
    product = Product(**values)
    db.session.add(product)
    db.session.commit()
    return product


def save_product(product):
    db.session.commit()
    return product
