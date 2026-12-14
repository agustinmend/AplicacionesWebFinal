from functools import wraps

from flask import g, request

from shared_auth.decorators import check_permissions
from shared_auth.decorators import get_token_auth_header as extract_token
from .tokens import verify_decode_jwt


def get_token_auth_header():
    """React envía el Access Token mediante Authorization, sin sesiones Flask."""
    return extract_token(request.headers.get("Authorization"))


def requires_auth(*permissions):
    """Encadena Bearer, validación JWT y todos los permisos solicitados."""
    def requires_auth_decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if not hasattr(g, "auth0"):
                token = get_token_auth_header()
                payload = verify_decode_jwt(token)
                g.auth0 = {"token": token, "payload": payload}
            payload = g.auth0["payload"]
            for permission in permissions:
                check_permissions(permission, payload)
            # Usar un argumento nombrado evita duplicarlo con decoradores anidados.
            kwargs["payload"] = payload
            return f(*args, **kwargs)

        return wrapper
    return requires_auth_decorator
