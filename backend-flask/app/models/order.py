from sqlalchemy import func

from ..extensions import db

ORDER_TYPES = ("DIRECT", "CUSTOM")
ORDER_ORIGINS = ("IN_STORE", "ONLINE")
ORDER_STATUSES = ("PENDING_REVIEW", "REGISTERED", "CONFIRMED", "IN_MANUFACTURING", "READY", "DELIVERED", "CANCELLED", "REJECTED")


class Order(db.Model):
    __tablename__ = "orders"

    id = db.Column(db.BigInteger, primary_key=True)
    customer_id = db.Column(db.BigInteger, db.ForeignKey("content.customers.id"), nullable=False)
    branch_id = db.Column(db.BigInteger, db.ForeignKey("content.branches.id"), nullable=False)
    created_by_id = db.Column(db.BigInteger, db.ForeignKey("content.users.id"), nullable=False)
    promotion_id = db.Column(db.BigInteger, db.ForeignKey("content.promotions.id"), nullable=True)
    order_type = db.Column(db.String(20), nullable=False)
    origin = db.Column(db.String(20), nullable=False)
    status = db.Column(db.String(30), nullable=False)
    discount_amount = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    discount_reason = db.Column(db.Text, nullable=True)
    discount_applied_by_id = db.Column(db.BigInteger, db.ForeignKey("content.users.id"), nullable=True)
    minimum_deposit_percentage = db.Column(db.Numeric(5, 2), nullable=False)
    manufacturing_cost = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    estimated_delivery_date = db.Column(db.Date, nullable=True)
    delivered_at = db.Column(db.DateTime(timezone=True), nullable=True)
    created_at = db.Column(db.DateTime(timezone=True), server_default=func.now(), nullable=False)

    customer = db.relationship("Customer")
    branch = db.relationship("Branch")
    created_by = db.relationship("User", foreign_keys=[created_by_id])
    items = db.relationship("OrderItem", back_populates="order", order_by="OrderItem.id")


class OrderItem(db.Model):
    __tablename__ = "order_items"

    id = db.Column(db.BigInteger, primary_key=True)
    order_id = db.Column(db.BigInteger, db.ForeignKey("content.orders.id"), nullable=False)
    product_id = db.Column(db.BigInteger, db.ForeignKey("content.products.id"), nullable=False)
    prescription_id = db.Column(db.BigInteger, db.ForeignKey("content.prescriptions.id"), nullable=True)
    quantity = db.Column(db.Integer, nullable=False)
    unit_price = db.Column(db.Numeric(12, 2), nullable=False)
    unit_cost = db.Column(db.Numeric(12, 2), nullable=False)

    order = db.relationship("Order", back_populates="items")
    product = db.relationship("Product")
