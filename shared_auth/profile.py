import json
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .errors import AuthError


def get_user_profile(payload, token, domain):
    """Obtiene datos confiables para /auth/me, sin consultar ni modificar usuarios."""
    profile = payload
    if not payload.get("name"):
        domain = (domain or "").removeprefix("https://").rstrip("/")
        request = Request(f"https://{domain}/userinfo", headers={"Authorization": f"Bearer {token}"})
        try:
            with urlopen(request, timeout=5) as response:
                profile = json.load(response)
        except HTTPError as error:
            status_code = 401 if error.code == 401 else 503
            code = "UNAUTHORIZED" if status_code == 401 else "AUTH0_UNAVAILABLE"
            raise AuthError({"code": code, "description": "No se pudo obtener el perfil de Auth0."}, status_code) from error
        except (URLError, TimeoutError, ValueError) as error:
            raise AuthError({"code": "AUTH0_UNAVAILABLE", "description": "No se pudo obtener el perfil de Auth0."}, 503) from error

    if not isinstance(profile, dict) or profile.get("sub") != payload["sub"]:
        raise AuthError({"code": "UNAUTHORIZED", "description": "El perfil no corresponde al token."}, 401)
    name = profile.get("name") or profile.get("nickname")
    email = profile.get("email")
    if not isinstance(name, str) or not name.strip() or len(name) > 150:
        raise AuthError({"code": "AUTH0_UNAVAILABLE", "description": "Auth0 no proporcionó un nombre válido."}, 503)
    if email is not None and (not isinstance(email, str) or len(email) > 255):
        raise AuthError({"code": "AUTH0_UNAVAILABLE", "description": "Auth0 no proporcionó un correo válido."}, 503)
    return {"full_name": name, "email": email}
