import logging

from django.db import DatabaseError
from django.http import JsonResponse
from rest_framework.response import Response
from rest_framework.views import exception_handler

from core.auth import AuthError
from common.serializers import auth_error_to_dict, error_to_dict
from core.services.errors import BusinessRuleError, ConflictError, NotFoundError, ValidationError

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


def api_exception_handler(error, context):
    if isinstance(error, AuthError):
        response = Response(auth_error_to_dict(error), status=error.status_code)
        if error.status_code == 401:
            response["WWW-Authenticate"] = "Bearer"
        return response
    if isinstance(error, BusinessRuleError):
        status, code = 422, "BUSINESS_RULE_ERROR"
        if isinstance(error, ValidationError):
            status, code = 400, "VALIDATION_ERROR"
        elif isinstance(error, NotFoundError):
            status, code = 404, "NOT_FOUND"
        elif isinstance(error, ConflictError):
            status, code = 409, "CONFLICT"
        return Response(error_to_dict(code, str(error), error.fields), status=status)
    response = exception_handler(error, context)
    if response is not None:
        code, message = HTTP_ERRORS.get(response.status_code, ("HTTP_ERROR", "Error de solicitud."))
        response.data = error_to_dict(code, message)
        return response
    logger.error("Error de API", exc_info=error)
    if isinstance(error, DatabaseError):
        return Response(error_to_dict("SERVICE_UNAVAILABLE", "Base de datos no disponible."), status=503)
    return Response(error_to_dict("INTERNAL_ERROR", "Error interno del servidor."), status=500)


def bad_request(request, exception):
    return JsonResponse(error_to_dict("BAD_REQUEST", "Solicitud inválida."), status=400)


def permission_denied(request, exception):
    return JsonResponse(error_to_dict("FORBIDDEN", "Acceso denegado."), status=403)


def not_found(request, exception=None):
    return JsonResponse(error_to_dict("NOT_FOUND", "Recurso no encontrado."), status=404)


def server_error(request):
    return JsonResponse(error_to_dict("INTERNAL_ERROR", "Error interno del servidor."), status=500)
