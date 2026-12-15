from sqlalchemy import func

from ..extensions import db

MOVEMENT_TYPES = ("ENTRY", "DEFECT", "LOSS", "RESERVE", "RELEASE", "EXIT")


class InventoryMovement(db.Model):
    __tablename__ = "inventory_movements"

    id = db.Column(db.BigInteger, primary_key=True)
    inventory_id = db.Column(db.BigInteger, db.ForeignKey("content.inventory.id"), nullable=False)
    order_item_id = db.Column(db.BigInteger, db.ForeignKey("content.order_items.id"), nullable=True)
    movement_type = db.Column(db.String(20), nullable=False)
    from_reserved = db.Column(db.Boolean, nullable=False, default=False)
    quantity = db.Column(db.Integer, nullable=False)
    unit_cost = db.Column(db.Numeric(12, 2), nullable=False)
    reason = db.Column(db.Text, nullable=True)
    performed_by_id = db.Column(db.BigInteger, db.ForeignKey("content.users.id"), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), server_default=func.now(), nullable=False)

    inventory = db.relationship("Inventory")
