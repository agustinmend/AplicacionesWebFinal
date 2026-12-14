from rest_framework.response import Response

from . import AuthError


def handle_auth_error(error: AuthError):
    headers = {"WWW-Authenticate": "Bearer"} if error.status_code == 401 else {}
    return Response(
        {"error": {"code": error.error["code"], "message": error.error["description"]}},
        status=error.status_code,
        headers=headers,
    )
