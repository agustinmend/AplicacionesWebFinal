from functools import wraps

from django.conf import settings
from rest_framework.decorators import api_view
from rest_framework.response import Response

from core.services.identity import get_profile
from shared_auth.auth0 import SecurityError, bearer_token, get_validator


def validator():
    return get_validator(settings.AUTH0_DOMAIN, settings.AUTH0_AUDIENCE, settings.AUTH0_ROLES_CLAIM)


def requires_auth(*permissions):
    def decorate(endpoint):
        @wraps(endpoint)
        def wrapped(request, *args, **kwargs):
            if not hasattr(request, "auth0"):
                token = bearer_token(request.headers.get("Authorization"))
                request.auth0 = {"token": token, "claims": validator().validate(token)}
            if not set(permissions).issubset(request.auth0["claims"]["permissions"]):
                raise SecurityError("FORBIDDEN")
            return endpoint(request, *args, **kwargs)
        return wrapped
    return decorate


@api_view(["GET"])
@requires_auth()
def me(request):
    return Response(get_profile(request.auth0, validator()))
