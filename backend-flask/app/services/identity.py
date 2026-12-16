from app.extensions import db
from app.repositories.users import find_user_id as repository_find_user_id, save_user


def find_user_id(auth0_sub):
    with db.session.begin():
        return repository_find_user_id(auth0_sub)


def sync_user(auth0_sub, full_name, email=None):
    with db.session.begin():
        user = save_user(auth0_sub, full_name, email)
    return user
