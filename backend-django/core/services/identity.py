from core.repositories.users import save_user


def sync_user(auth0_sub, full_name, email=None):
    return save_user(auth0_sub, full_name, email)
