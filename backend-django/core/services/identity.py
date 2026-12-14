from core.repositories.users import upsert_user


def sync_user(auth0_sub, full_name, email=None):
    """Registra o actualiza la identidad local y devuelve sus datos públicos."""
    user = upsert_user(auth0_sub, full_name, email)
    return {"id": user.id, "full_name": user.full_name, "email": user.email}
