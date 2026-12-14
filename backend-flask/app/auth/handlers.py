from flask import jsonify

from . import AuthError


def handle_auth_error(error: AuthError):
    """Conserva el contrato JSON de las API y la cabecera Bearer del error 401."""
    response = jsonify(error={"code": error.error["code"], "message": error.error["description"]})
    response.status_code = error.status_code
    if error.status_code == 401:
        response.headers["WWW-Authenticate"] = "Bearer"
    return response
