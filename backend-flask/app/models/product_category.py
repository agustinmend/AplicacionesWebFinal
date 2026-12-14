from ..extensions import db


class ProductCategory(db.Model):
    __tablename__ = "product_categories"

    id = db.Column(db.BigInteger, primary_key=True)
    name = db.Column(db.String(100), nullable=False, unique=True)
    description = db.Column(db.Text, nullable=True)
