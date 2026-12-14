from sqlalchemy.dialects.postgresql import insert

from app.extensions import db
from app.models.user import User


def upsert_user(subject, fields):
    statement = insert(User).values(auth0_sub=subject, **fields)
    statement = statement.on_conflict_do_update(
        index_elements=[User.auth0_sub], set_=fields,
    ).returning(User.id, User.full_name, User.email)
    return dict(db.session.execute(statement).mappings().one())
