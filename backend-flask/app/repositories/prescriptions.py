from sqlalchemy import or_
from sqlalchemy.orm import joinedload

from ..extensions import db
from ..models.customer import Customer
from ..models.prescription import Prescription


def list_prescriptions(customer_id, branch_id, origin, date_from, date_to, search, offset, limit, sort_by, sort_order):
    query = Prescription.query.join(Prescription.customer).options(
        joinedload(Prescription.customer), joinedload(Prescription.branch), joinedload(Prescription.registered_by),
    )
    if customer_id is not None:
        query = query.filter(Prescription.customer_id == customer_id)
    if branch_id is not None:
        query = query.filter(Prescription.branch_id == branch_id)
    if origin:
        query = query.filter(Prescription.origin == origin)
    if date_from is not None:
        query = query.filter(Prescription.prescribed_at >= date_from)
    if date_to is not None:
        query = query.filter(Prescription.prescribed_at <= date_to)
    if search:
        query = query.filter(or_(Customer.full_name.ilike(search, escape="\\"), Customer.phone.ilike(search, escape="\\")))
    total = query.count()
    column = {"prescribed_at": Prescription.prescribed_at, "customer_name": Customer.full_name, "origin": Prescription.origin, "id": Prescription.id}[sort_by]
    query = query.order_by(column.desc(), Prescription.id.desc()) if sort_order == "desc" else query.order_by(column, Prescription.id)
    return query.offset(offset).limit(limit).all(), total


def get_prescription(prescription_id):
    return Prescription.query.options(joinedload(Prescription.customer), joinedload(Prescription.branch), joinedload(Prescription.registered_by)).filter_by(id=prescription_id).first()


def create_prescription(values, user_id):
    prescription = Prescription(**values, registered_by_id=user_id)
    db.session.add(prescription)
    db.session.commit()
    return prescription


def list_customer_references(customer_id, offset, limit):
    query = db.session.query(Prescription.id, Prescription.prescribed_at, Prescription.origin).filter(Prescription.customer_id == customer_id)
    return query.order_by(Prescription.prescribed_at.desc(), Prescription.id.desc()).offset(offset).limit(limit).all(), query.count()
