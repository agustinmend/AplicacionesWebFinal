from app.extensions import db
from app.repositories.users import upsert_user
from shared_auth.auth0 import identity_fields


def get_profile(auth, validator):
    claims = auth["claims"]
    identity = validator.identity(claims, auth["token"])
    fields = identity_fields(identity)
    with db.session.begin():
        profile = upsert_user(claims["sub"], fields)
    return {
        **profile,
        "roles": claims[validator.roles_claim],
        "permissions": claims["permissions"],
    }
