import json
import time
import uuid
from unittest.mock import Mock

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from common.auth.tokens import jwks_client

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
def auth_jwks(signing_key, monkeypatch):
    jwks_client.cache_clear()
    client = jwks_client(DOMAIN)
    jwk = {**json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(signing_key.public_key())), "kid": "test-key", "use": "sig", "alg": "RS256"}
    download = Mock(return_value={"keys": [jwk]})
    monkeypatch.setattr(client, "fetch_data", download)
    monkeypatch.setattr("common.auth.tokens.jwks_client", lambda domain: client)
    yield client
    jwks_client.cache_clear()
