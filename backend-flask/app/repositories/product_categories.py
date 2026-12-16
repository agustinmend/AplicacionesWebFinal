from ..extensions import db
from ..models.product_category import ProductCategory


def list_categories():
    return ProductCategory.query.order_by(ProductCategory.name, ProductCategory.id).all()


def get_category(category_id):
    return db.session.get(ProductCategory, category_id)
