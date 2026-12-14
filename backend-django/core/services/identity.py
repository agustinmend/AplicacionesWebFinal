from core.repositories.users import upsert_user
from shared_auth.auth0 import identity_fields


def get_profile(auth, validator):
    claims = auth["claims"]
    identity = validator.identity(claims, auth["token"])
    profile = upsert_user(claims["sub"], identity_fields(identity))
    return {
        **profile,
        "roles": claims[validator.roles_claim],
        "permissions": claims["permissions"],
    }
