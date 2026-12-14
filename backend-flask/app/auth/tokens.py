from flask import current_app

from shared_auth.tokens import verify_decode_jwt as decode_token


def verify_decode_jwt(token):
    """Valida el token con las claves públicas asociadas a esta aplicación."""
    return decode_token(
        token,
        current_app.config["AUTH0_DOMAIN"],
        current_app.config["AUTH0_AUDIENCE"],
        current_app.extensions["auth0_jwks"],
        current_app.config["AUTH0_ROLES_CLAIM"],
    )
