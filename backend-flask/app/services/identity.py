from app.extensions import db
from app.repositories.users import upsert_user


def sync_user(auth0_sub, full_name, email=None):
    """Registra o actualiza la identidad local en una transacción."""
    with db.session.begin():
        user = upsert_user(auth0_sub, full_name, email)
        profile = {"id": user["id"], "full_name": user["full_name"], "email": user["email"]}
    return profile
