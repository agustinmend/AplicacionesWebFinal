import json
import time
import uuid

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from shared_auth.auth0 import get_validator

DOMAIN = "auth.example.test"
AUDIENCE = "https://api.example.test"
ROLES_CLAIM = "https://api.optica-rio.com/roles"


@pytest.fixture(scope="session")
def signing_key():
    return rsa.generate_private_key(public_exponent=65537, key_size=2048)


@pytest.fixture
def claims():
    return {
        "iss": f"https://{DOMAIN}/", "aud": AUDIENCE,
        "exp": int(time.time()) + 300,
        "sub": "spec001-tests|" + str(uuid.uuid4()),
        "name": "Usuario de prueba", "email": None,
        "permissions": ["read:orders", "update:orders"],
        ROLES_CLAIM: ["ADMIN", "RECEPTIONIST"],
    }


@pytest.fixture
def token_factory(signing_key, claims):
    def create(**changes):
        payload = {**claims, **changes}
        return jwt.encode(payload, signing_key, algorithm="RS256", headers={"kid": "test-key"})
    return create


@pytest.fixture
def auth_validator(signing_key, monkeypatch):
    get_validator.cache_clear()
    validator = get_validator(DOMAIN, AUDIENCE, ROLES_CLAIM)
    jwk = {**json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(signing_key.public_key())), "kid": "test-key", "use": "sig", "alg": "RS256"}
    # Se sustituye únicamente la descarga. La selección JWKS y la firma RSA son reales.
    from unittest.mock import Mock
    download = Mock(return_value={"keys": [jwk]})
    monkeypatch.setattr(validator.jwks, "fetch_data", download)
    yield validator
    get_validator.cache_clear()
