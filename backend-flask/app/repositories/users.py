from sqlalchemy.dialects.postgresql import insert

from app.extensions import db
from app.models.user import User


def get_user(user_id):
    return db.session.get(User, user_id)


def find_user_id(auth0_sub):
    return db.session.query(User.id).filter_by(auth0_sub=auth0_sub).scalar()


def save_user(auth0_sub, full_name, email):
    statement = insert(User).values(auth0_sub=auth0_sub, full_name=full_name, email=email)
    statement = statement.on_conflict_do_update(
        index_elements=[User.auth0_sub], set_={"full_name": full_name, "email": email},
    ).returning(User.id, User.full_name, User.email)
    return db.session.execute(statement).one()
