from django.conf import settings
from rest_framework.decorators import api_view
from rest_framework.response import Response

from core.auth import requires_auth
from core.services.identity import sync_user
from shared_auth.profile import get_user_profile


@api_view(["GET"])
@requires_auth()
def me(request, payload):
    profile = get_user_profile(payload, request.auth0["token"], settings.AUTH0_DOMAIN)
    user = sync_user(payload["sub"], profile["full_name"], profile["email"])
    return Response({
        **user,
        "roles": payload[settings.AUTH0_ROLES_CLAIM],
        "permissions": payload["permissions"],
    })
