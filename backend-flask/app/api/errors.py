from flask import jsonify
from sqlalchemy.exc import SQLAlchemyError
from werkzeug.exceptions import HTTPException

from shared_auth.auth0 import SecurityError

HTTP_ERRORS = {
    400: ("BAD_REQUEST", "Solicitud inválida."),
    401: ("UNAUTHORIZED", "Autenticación requerida."),
    403: ("FORBIDDEN", "Acceso denegado."),
    404: ("NOT_FOUND", "Recurso no encontrado."),
    405: ("METHOD_NOT_ALLOWED", "Método no permitido."),
    503: ("SERVICE_UNAVAILABLE", "Servicio no disponible."),
}


def register_error_handlers(app):
    @app.errorhandler(SecurityError)
    def handle_security_error(error):
        status = {"UNAUTHORIZED": 401, "FORBIDDEN": 403, "AUTH0_UNAVAILABLE": 503}[error.code]
        message = HTTP_ERRORS[status][1]
        response = jsonify(error={"code": error.code, "message": message})
        response.status_code = status
        if status == 401:
            response.headers["WWW-Authenticate"] = "Bearer"
        return response

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        code, message = HTTP_ERRORS.get(error.code, ("HTTP_ERROR", "Error de solicitud."))
        response = error.get_response()
        response.data = app.json.dumps({"error": {"code": code, "message": message}})
        response.content_type = "application/json"
        return response

    @app.errorhandler(SQLAlchemyError)
    def handle_database_error(error):
        app.logger.error("Falló la comprobación de PostgreSQL", exc_info=error)
        return jsonify(error={"code": "SERVICE_UNAVAILABLE", "message": "Base de datos no disponible."}), 503

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        app.logger.error("Error inesperado", exc_info=error)
        return jsonify(error={"code": "INTERNAL_ERROR", "message": "Error interno del servidor."}), 500
