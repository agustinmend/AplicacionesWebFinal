from rest_framework.decorators import api_view
from rest_framework.response import Response

from core.services.health import get_health


@api_view(["GET"])
def health(request):
    return Response(get_health())
