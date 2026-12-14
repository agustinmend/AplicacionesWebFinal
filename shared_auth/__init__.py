"""Funciones Auth0 compartidas; sin objetos de solicitud ni acceso al ORM."""

from .decorators import check_permissions, get_token_auth_header
from .errors import AuthError
from .profile import get_user_profile
from .tokens import jwks_client, verify_decode_jwt

__all__ = [
    "AuthError",
    "check_permissions",
    "get_token_auth_header",
    "get_user_profile",
    "jwks_client",
    "verify_decode_jwt",
]
