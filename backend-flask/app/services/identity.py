from app.extensions import db
from app.repositories.users import save_user


def sync_user(auth0_sub, full_name, email=None):
    with db.session.begin():
        user = save_user(auth0_sub, full_name, email)
    return user
