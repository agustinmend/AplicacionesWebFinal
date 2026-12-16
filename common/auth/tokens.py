from functools import lru_cache

import jwt

from .errors import AuthError

ALGORITHMS = ["RS256"]


@lru_cache(maxsize=8)
def jwks_client(domain):
    domain = (domain or "").removeprefix("https://").rstrip("/")
    return jwt.PyJWKClient(
        f"https://{domain}/.well-known/jwks.json",
        cache_jwk_set=True,
        lifespan=300,
        timeout=3,
    )


def verify_decode_jwt(token, domain, audience, roles_claim):
    domain = (domain or "").removeprefix("https://").rstrip("/")
    if not domain or not audience:
        raise AuthError({
            "code": "AUTH0_UNAVAILABLE",
            "description": "La configuración de Auth0 no está disponible.",
        }, 503)
    try:
        header = jwt.get_unverified_header(token)
        if header.get("alg") != "RS256" or not isinstance(header.get("kid"), str) or not header["kid"]:
            raise AuthError({"code": "UNAUTHORIZED", "description": "Cabecera JWT inválida."}, 401)
        for attempt in range(2):
            try:
                signing_key = jwks_client(domain).get_signing_key_from_jwt(token)
                break
            except jwt.PyJWKClientConnectionError:
                if attempt == 1:
                    raise
        payload = jwt.decode(
            token,
            signing_key.key,
            algorithms=ALGORITHMS,
            audience=audience,
            issuer=f"https://{domain}/",
            options={"require": ["exp", "iss", "aud", "sub"]},
        )
    except jwt.ExpiredSignatureError as error:
        raise AuthError({"code": "UNAUTHORIZED", "description": "El token ha expirado."}, 401) from error
    except (jwt.InvalidAudienceError, jwt.InvalidIssuerError) as error:
        raise AuthError({"code": "UNAUTHORIZED", "description": "Emisor o audiencia incorrectos."}, 401) from error
    except jwt.PyJWKClientConnectionError as error:
        raise AuthError({"code": "AUTH0_UNAVAILABLE", "description": "No se pudieron obtener las claves públicas."}, 503) from error
    except jwt.PyJWKClientError as error:
        raise AuthError({"code": "UNAUTHORIZED", "description": "No se encontró la clave del token."}, 401) from error
    except jwt.InvalidTokenError as error:
        raise AuthError({"code": "UNAUTHORIZED", "description": "Token inválido."}, 401) from error

    if not isinstance(payload["sub"], str) or not payload["sub"].strip() or len(payload["sub"]) > 255:
        raise AuthError({"code": "UNAUTHORIZED", "description": "Identificador de usuario inválido."}, 401)
    for claim in ("permissions", roles_claim):
        values = payload.setdefault(claim, [])
        if not isinstance(values, list) or any(not isinstance(value, str) or not value.strip() for value in values):
            raise AuthError({"code": "UNAUTHORIZED", "description": "Roles o permisos malformados."}, 401)
    return payload
