from ..extensions import db
from ..models.commercial_policy import CommercialPolicy


def get_policy():
    return db.session.get(CommercialPolicy, 1)


def save_policy(policy):
    db.session.commit()
    return policy
