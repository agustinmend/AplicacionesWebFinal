from functools import wraps

from shared_auth.decorators import check_permissions
from shared_auth.decorators import get_token_auth_header as extract_token
from .tokens import verify_decode_jwt


def get_token_auth_header(request):
    """Extrae el Access Token enviado por React; no utiliza la sesión Admin."""
    return extract_token(request.headers.get("Authorization"))


def requires_auth(*permissions):
    """Encadena Bearer, validación JWT y todos los permisos solicitados."""
    def requires_auth_decorator(f):
        @wraps(f)
        def wrapper(request, *args, **kwargs):
            if not hasattr(request, "auth0"):
                token = get_token_auth_header(request)
                payload = verify_decode_jwt(token)
                request.auth0 = {"token": token, "payload": payload}
            payload = request.auth0["payload"]
            for permission in permissions:
                check_permissions(permission, payload)
            kwargs["payload"] = payload
            return f(request, *args, **kwargs)

        return wrapper
    return requires_auth_decorator
