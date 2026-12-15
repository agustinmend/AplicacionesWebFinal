from core.repositories import users


def sync_user(auth0_sub, full_name, email=None):
    return users.save_user(auth0_sub, full_name, email)


def find_user_id(auth0_sub):
    return users.find_user_id(auth0_sub)
