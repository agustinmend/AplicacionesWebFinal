from ..extensions import db
from ..models.customer import Customer
from ..models.user import User


def lock_user(auth0_sub):
    return User.query.filter_by(auth0_sub=auth0_sub).with_for_update().first()


def lock_customer(customer_id):
    return Customer.query.filter_by(id=customer_id).with_for_update().first()


def customer_for_user(user_id):
    return Customer.query.filter_by(user_id=user_id).first()


def save_customer(customer):
    db.session.flush()
    return customer
