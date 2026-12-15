from ..extensions import db


class Prescription(db.Model):
    __tablename__ = "prescriptions"

    id = db.Column(db.BigInteger, primary_key=True)
    customer_id = db.Column(db.BigInteger, db.ForeignKey("content.customers.id"), nullable=False)
    registered_by_id = db.Column(db.BigInteger, db.ForeignKey("content.users.id"), nullable=False)
    branch_id = db.Column(db.BigInteger, db.ForeignKey("content.branches.id"), nullable=False)
    origin = db.Column(db.String(20), nullable=False)
    external_professional = db.Column(db.String(150), nullable=True)
    prescribed_at = db.Column(db.Date, nullable=False)
    right_sphere = db.Column(db.Numeric(5, 2), nullable=True)
    right_cylinder = db.Column(db.Numeric(5, 2), nullable=True)
    right_axis = db.Column(db.SmallInteger, nullable=True)
    right_addition = db.Column(db.Numeric(5, 2), nullable=True)
    right_pupillary_distance = db.Column(db.Numeric(5, 2), nullable=True)
    left_sphere = db.Column(db.Numeric(5, 2), nullable=True)
    left_cylinder = db.Column(db.Numeric(5, 2), nullable=True)
    left_axis = db.Column(db.SmallInteger, nullable=True)
    left_addition = db.Column(db.Numeric(5, 2), nullable=True)
    left_pupillary_distance = db.Column(db.Numeric(5, 2), nullable=True)

    customer = db.relationship("Customer")
    registered_by = db.relationship("User")
    branch = db.relationship("Branch")
