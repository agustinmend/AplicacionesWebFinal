from functools import wraps

from flask import current_app, g, request

from common.auth.decorators import check_permissions
from common.auth.decorators import get_token_auth_header as extract_token
from common.auth.tokens import verify_decode_jwt


def get_token_auth_header():
    return extract_token(request.headers.get("Authorization"))


def requires_auth(*permissions):
    def requires_auth_decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if not hasattr(g, "auth0"):
                token = get_token_auth_header()
                payload = verify_decode_jwt(
                    token,
                    current_app.config["AUTH0_DOMAIN"],
                    current_app.config["AUTH0_AUDIENCE"],
                    current_app.config["AUTH0_ROLES_CLAIM"],
                )
                g.auth0 = {"token": token, "payload": payload}
            payload = g.auth0["payload"]
            for permission in permissions:
                check_permissions(permission, payload)
            kwargs["payload"] = payload
            return f(*args, **kwargs)

        return wrapper
    return requires_auth_decorator
