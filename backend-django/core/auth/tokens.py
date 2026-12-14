from functools import lru_cache

from django.conf import settings

from shared_auth.tokens import jwks_client
from shared_auth.tokens import verify_decode_jwt as decode_token


@lru_cache(maxsize=8)
def get_jwks_client(domain):
    """Conserva el cliente y su caché JWKS entre solicitudes de Django."""
    return jwks_client(domain)


def verify_decode_jwt(token):
    return decode_token(
        token,
        settings.AUTH0_DOMAIN,
        settings.AUTH0_AUDIENCE,
        get_jwks_client(settings.AUTH0_DOMAIN),
        settings.AUTH0_ROLES_CLAIM,
    )
