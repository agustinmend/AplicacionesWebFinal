from core.models import User


def upsert_user(auth0_sub, full_name, email):
    user, _ = User.objects.update_or_create(
        auth0_sub=auth0_sub,
        defaults={"full_name": full_name, "email": email},
    )
    return user
