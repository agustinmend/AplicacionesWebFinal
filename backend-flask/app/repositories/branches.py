from ..extensions import db
from ..models.branch import Branch


def list_branches():
    return Branch.query.order_by(Branch.name, Branch.id).all()


def get_branch(branch_id):
    return db.session.get(Branch, branch_id)
