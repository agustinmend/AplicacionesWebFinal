from django.conf import settings
from rest_framework.decorators import api_view
from rest_framework.response import Response

from core.auth import requires_auth
from core.services.identity import sync_user
from common.auth.profile import get_user_profile
from common.serializers import profile_to_dict


@api_view(["GET"])
@requires_auth()
def me(request, payload):
    profile = get_user_profile(payload, request.auth0["token"], settings.AUTH0_DOMAIN)
    user = sync_user(payload["sub"], profile["full_name"], profile["email"])
    return Response(profile_to_dict(user, payload, settings.AUTH0_ROLES_CLAIM))
