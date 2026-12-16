from sqlalchemy.dialects.postgresql import insert

from app.extensions import db
from app.models.user import User


def save_user(auth0_sub, full_name, email):
    statement = insert(User).values(auth0_sub=auth0_sub, full_name=full_name, email=email)
    statement = statement.on_conflict_do_update(
        index_elements=[User.auth0_sub], set_={"full_name": full_name, "email": email},
    ).returning(User.id, User.full_name, User.email)
    return db.session.execute(statement).one()
