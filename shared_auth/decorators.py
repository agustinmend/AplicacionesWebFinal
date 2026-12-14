from .errors import AuthError


def get_token_auth_header(authorization):
    """Extrae el Access Token de Authorization: Bearer TOKEN."""
    parts = authorization.split() if isinstance(authorization, str) else []
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise AuthError({
            "code": "UNAUTHORIZED",
            "description": "Se requiere un Access Token en la cabecera Bearer.",
        }, 401)
    return parts[1]


def check_permissions(permission, payload):
    """Comprueba un permiso del token validado; un claim ausente equivale a []."""
    if permission and permission not in payload.get("permissions", []):
        raise AuthError({
            "code": "FORBIDDEN",
            "description": "No tiene el permiso requerido para esta operación.",
        }, 403)
    return True
