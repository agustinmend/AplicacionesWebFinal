from functools import wraps

from django.conf import settings

from common.auth.decorators import check_permissions
from common.auth.decorators import get_token_auth_header as extract_token
from common.auth.tokens import verify_decode_jwt


def get_token_auth_header(request):
    return extract_token(request.headers.get("Authorization"))


def requires_auth(*permissions):
    def requires_auth_decorator(f):
        @wraps(f)
        def wrapper(request, *args, **kwargs):
            if not hasattr(request, "auth0"):
                token = get_token_auth_header(request)
                payload = verify_decode_jwt(
                    token,
                    settings.AUTH0_DOMAIN,
                    settings.AUTH0_AUDIENCE,
                    settings.AUTH0_ROLES_CLAIM,
                )
                request.auth0 = {"token": token, "payload": payload}
            payload = request.auth0["payload"]
            for permission in permissions:
                check_permissions(permission, payload)
            kwargs["payload"] = payload
            return f(request, *args, **kwargs)

        return wrapper
    return requires_auth_decorator
