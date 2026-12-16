from rest_framework.decorators import api_view
from rest_framework.response import Response

from core.services.health import check_health
from common.serializers import health_to_dict


@api_view(["GET"])
def health(request):
    check_health()
    return Response(health_to_dict("django"))
