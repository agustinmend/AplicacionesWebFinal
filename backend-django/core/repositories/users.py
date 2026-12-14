from core.models import User


def upsert_user(subject, fields):
    user, _ = User.objects.update_or_create(auth0_sub=subject, defaults=fields)
    return {"id": user.id, "full_name": user.full_name, "email": user.email}
