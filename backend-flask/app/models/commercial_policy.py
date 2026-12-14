from sqlalchemy import func

from ..extensions import db


class CommercialPolicy(db.Model):
    __tablename__ = "commercial_policies"

    id = db.Column(db.BigInteger, primary_key=True)
    default_markup_percentage = db.Column(db.Numeric(8, 2), nullable=False)
    receptionist_sale_limit = db.Column(db.Numeric(12, 2), nullable=False)
    receptionist_max_discount = db.Column(db.Numeric(12, 2), nullable=False)
    minimum_deposit_percentage = db.Column(db.Numeric(5, 2), nullable=False)
    updated_by_id = db.Column(db.BigInteger, db.ForeignKey("content.users.id"), nullable=True)
    updated_at = db.Column(db.DateTime(timezone=True), server_default=func.now(), nullable=False)
