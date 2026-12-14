import logging

from django.db import DatabaseError
from django.http import JsonResponse
from rest_framework.response import Response
from rest_framework.views import exception_handler

from shared_auth.auth0 import SecurityError

logger = logging.getLogger(__name__)
HTTP_ERRORS = {
    400: ("BAD_REQUEST", "Solicitud inválida."),
    401: ("UNAUTHORIZED", "Autenticación requerida."),
    403: ("FORBIDDEN", "Acceso denegado."),
    404: ("NOT_FOUND", "Recurso no encontrado."),
    405: ("METHOD_NOT_ALLOWED", "Método no permitido."),
    415: ("UNSUPPORTED_MEDIA_TYPE", "Tipo de contenido no permitido."),
    429: ("TOO_MANY_REQUESTS", "Demasiadas solicitudes."),
}


def error_body(code, message):
    return {"error": {"code": code, "message": message}}


def api_exception_handler(exc, context):
    if isinstance(exc, SecurityError):
        status = {"UNAUTHORIZED": 401, "FORBIDDEN": 403, "AUTH0_UNAVAILABLE": 503}[exc.code]
        message = HTTP_ERRORS[status][1] if status != 503 else "Servicio de identidad no disponible."
        headers = {"WWW-Authenticate": "Bearer"} if status == 401 else {}
        return Response(error_body(exc.code, message), status=status, headers=headers)
    response = exception_handler(exc, context)
    if response is not None:
        code, message = HTTP_ERRORS.get(response.status_code, ("HTTP_ERROR", "Error de solicitud."))
        response.data = error_body(code, message)
        return response
    logger.error("Error de API", exc_info=exc)
    if isinstance(exc, DatabaseError):
        return Response(error_body("SERVICE_UNAVAILABLE", "Base de datos no disponible."), status=503)
    return Response(error_body("INTERNAL_ERROR", "Error interno del servidor."), status=500)


def bad_request(request, exception):
    return JsonResponse(error_body("BAD_REQUEST", "Solicitud inválida."), status=400)


def permission_denied(request, exception):
    return JsonResponse(error_body("FORBIDDEN", "Acceso denegado."), status=403)


def not_found(request, exception=None):
    return JsonResponse(error_body("NOT_FOUND", "Recurso no encontrado."), status=404)


def server_error(request):
    return JsonResponse(error_body("INTERNAL_ERROR", "Error interno del servidor."), status=500)
