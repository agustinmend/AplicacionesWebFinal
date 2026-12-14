from flask import jsonify
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.exceptions import HTTPException

from ..auth import AuthError
from ..services.errors import BusinessRuleError, NotFoundError, PermissionDeniedError, ValidationError
from common.serializers import auth_error_to_dict, error_to_dict

HTTP_ERRORS = {
    400: ("BAD_REQUEST", "Solicitud inválida."),
    401: ("UNAUTHORIZED", "Autenticación requerida."),
    403: ("FORBIDDEN", "Acceso denegado."),
    404: ("NOT_FOUND", "Recurso no encontrado."),
    405: ("METHOD_NOT_ALLOWED", "Método no permitido."),
    503: ("SERVICE_UNAVAILABLE", "Servicio no disponible."),
}


def register_error_handlers(app):
    @app.errorhandler(BusinessRuleError)
    def handle_business_rule(error):
        return jsonify(error_to_dict("BUSINESS_RULE_ERROR", str(error), error.fields)), 422

    @app.errorhandler(PermissionDeniedError)
    def handle_permission_denied(error):
        return jsonify(error_to_dict("FORBIDDEN", str(error))), 403

    @app.errorhandler(ValidationError)
    def handle_validation_error(error):
        return jsonify(error_to_dict("VALIDATION_ERROR", str(error), error.fields)), 400

    @app.errorhandler(NotFoundError)
    def handle_customer_not_found(error):
        return jsonify(error_to_dict(error.code, str(error))), 404

    @app.errorhandler(AuthError)
    def handle_auth_error(error):
        response = jsonify(auth_error_to_dict(error))
        response.status_code = error.status_code
        if error.status_code == 401:
            response.headers["WWW-Authenticate"] = "Bearer"
        return response

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        code, message = HTTP_ERRORS.get(error.code, ("HTTP_ERROR", "Error de solicitud."))
        response = error.get_response()
        response.data = app.json.dumps(error_to_dict(code, message))
        response.content_type = "application/json"
        return response

    @app.errorhandler(SQLAlchemyError)
    def handle_database_error(error):
        app.logger.error("Falló la comprobación de PostgreSQL", exc_info=error)
        return jsonify(error_to_dict("SERVICE_UNAVAILABLE", "Base de datos no disponible.")), 503

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        app.logger.error("Error inesperado", exc_info=error)
        return jsonify(error_to_dict("INTERNAL_ERROR", "Error interno del servidor.")), 500
