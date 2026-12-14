import json
from functools import lru_cache
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

import jwt


class SecurityError(Exception):
    def __init__(self, code):
        self.code = code
        super().__init__(code)


def bearer_token(authorization):
    parts = authorization.split() if isinstance(authorization, str) else []
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise SecurityError("UNAUTHORIZED")
    return parts[1]


class Auth0Validator:
    def __init__(self, domain, audience, roles_claim):
        self.domain = (domain or "").removeprefix("https://").rstrip("/")
        self.audience = audience
        self.roles_claim = roles_claim
        self.issuer = f"https://{self.domain}/"
        self.jwks = jwt.PyJWKClient(
            self.issuer + ".well-known/jwks.json",
            cache_jwk_set=True,
            lifespan=300,
            timeout=5,
        )

    def validate(self, token):
        if not self.domain or not self.audience:
            raise SecurityError("AUTH0_UNAVAILABLE")
        try:
            header = jwt.get_unverified_header(token)
            if header.get("alg") != "RS256" or not isinstance(header.get("kid"), str) or not header["kid"]:
                raise SecurityError("UNAUTHORIZED")
            key = self.jwks.get_signing_key_from_jwt(token)
            claims = jwt.decode(
                token,
                key.key,
                algorithms=["RS256"],
                audience=self.audience,
                issuer=self.issuer,
                options={"require": ["exp", "iss", "aud", "sub"]},
            )
        except jwt.PyJWKClientConnectionError as error:
            raise SecurityError("AUTH0_UNAVAILABLE") from error
        except jwt.PyJWTError as error:
            raise SecurityError("UNAUTHORIZED") from error
        if not isinstance(claims["sub"], str) or not claims["sub"].strip() or len(claims["sub"]) > 255:
            raise SecurityError("UNAUTHORIZED")
        for name in ("permissions", self.roles_claim):
            values = claims.setdefault(name, [])
            if not isinstance(values, list) or any(not isinstance(value, str) or not value.strip() for value in values):
                raise SecurityError("UNAUTHORIZED")
        return claims

    def identity(self, claims, token):
        # Solo el flujo /auth/me necesita datos personales; los decoradores no llaman UserInfo.
        profile = claims
        if not claims.get("name"):
            request = Request(
                self.issuer + "userinfo",
                headers={"Authorization": f"Bearer {token}"},
            )
            try:
                with urlopen(request, timeout=5) as response:
                    profile = json.load(response)
            except HTTPError as error:
                code = "UNAUTHORIZED" if error.code == 401 else "AUTH0_UNAVAILABLE"
                raise SecurityError(code) from error
            except (URLError, TimeoutError, ValueError) as error:
                raise SecurityError("AUTH0_UNAVAILABLE") from error
        if not isinstance(profile, dict) or profile.get("sub") != claims["sub"]:
            raise SecurityError("UNAUTHORIZED")
        return profile


@lru_cache(maxsize=8)
def get_validator(domain, audience, roles_claim):
    # Un cliente JWKS por configuración/proceso conserva la caché entre solicitudes.
    return Auth0Validator(domain, audience, roles_claim)


def identity_fields(profile):
    name = profile.get("name") or profile.get("nickname")
    email = profile.get("email")
    if not isinstance(name, str) or not name.strip() or len(name) > 150:
        raise SecurityError("AUTH0_UNAVAILABLE")
    if email is not None and (not isinstance(email, str) or len(email) > 255):
        raise SecurityError("AUTH0_UNAVAILABLE")
    return {"full_name": name, "email": email}
