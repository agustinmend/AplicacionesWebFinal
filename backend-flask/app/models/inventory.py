from ..extensions import db


class Inventory(db.Model):
    __tablename__ = "inventory"

    id = db.Column(db.BigInteger, primary_key=True)
    product_id = db.Column(db.BigInteger, db.ForeignKey("content.products.id"), nullable=False)
    branch_id = db.Column(db.BigInteger, db.ForeignKey("content.branches.id"), nullable=False)
    available_quantity = db.Column(db.Integer, nullable=False, default=0)
    reserved_quantity = db.Column(db.Integer, nullable=False, default=0)
    defective_quantity = db.Column(db.Integer, nullable=False, default=0)
    minimum_stock = db.Column(db.Integer, nullable=False, default=0)

    product = db.relationship("Product")
    branch = db.relationship("Branch")
