import io
import json
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from flask import jsonify
from sqlalchemy import delete, select

from app.auth import requires_auth
from common.auth.tokens import verify_decode_jwt
from app.extensions import db
from app.models.user import User
from app.services.identity import sync_user
from test_support.auth import AUDIENCE, DOMAIN, ROLES_CLAIM


@pytest.fixture
def secured(app, auth_jwks, claims):
    app.config.update(AUTH0_DOMAIN=DOMAIN, AUTH0_AUDIENCE=AUDIENCE, AUTH0_ROLES_CLAIM=ROLES_CLAIM)

    def context(payload):
        return jsonify(subject=payload["sub"])

    for name, permissions in [("private", ()), ("permission", ("read:orders",)), ("multiple", ("read:orders", "update:orders"))]:
        app.add_url_rule(f"/api/test/{name}", name, requires_auth(*permissions)(context), methods=["GET", "POST"])
    app.add_url_rule("/api/test/once", "once", requires_auth()(requires_auth("read:orders")(context)))
    yield app.test_client()
    with app.app_context():
        db.session.execute(delete(User).where(User.auth0_sub == claims["sub"]))
        db.session.commit()


@pytest.mark.parametrize("authorization", [None, "", "Bearer", "Basic abc", "Bearer a b", "Bearer invalid.jwt.token"])
def test_invalid_authorization(secured, authorization):
    headers = {} if authorization is None else {"Authorization": authorization}
    response = secured.get("/api/test/private", headers=headers)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.json["error"]["code"] == "UNAUTHORIZED"


@pytest.mark.parametrize("changes", [
    {"exp": 1}, {"iss": "https://wrong.example.test/"}, {"aud": "spa-client-id"},
    {"sub": ""}, {"sub": None}, {"sub": 123},
    {"permissions": "read:orders"}, {"permissions": None}, {"permissions": {"read:orders": True}},
    {"permissions": [1]}, {ROLES_CLAIM: "ADMIN"},
])
def test_invalid_claims(secured, token_factory, changes):
    response = secured.get("/api/test/private", headers={"Authorization": "Bearer " + token_factory(**changes)})
    assert response.status_code == 401


@pytest.mark.parametrize("missing", ["exp", "sub", "iss", "aud"])
def test_required_claims(secured, signing_key, claims, missing):
    payload = {name: value for name, value in claims.items() if name != missing}
    token = jwt.encode(payload, signing_key, algorithm="RS256", headers={"kid": "test-key"})
    assert secured.get("/api/test/private", headers={"Authorization": "Bearer " + token}).status_code == 401


def test_wrong_signature_and_algorithm(secured, claims):
    other_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    for key, algorithm in [(other_key, "RS256"), ("test-only-key-which-is-at-least-32-bytes", "HS256")]:
        token = jwt.encode(claims, key, algorithm=algorithm, headers={"kid": "test-key"})
        assert secured.get("/api/test/private", headers={"Authorization": "Bearer " + token}).status_code == 401


@pytest.mark.parametrize("path,permissions,status", [
    ("private", [], 200), ("permission", ["read:orders"], 200), ("permission", [], 403),
    ("multiple", ["read:orders"], 403), ("multiple", ["read:orders", "update:orders"], 200),
])
def test_permissions(secured, token_factory, path, permissions, status):
    response = secured.post("/api/test/" + path, headers={"Authorization": "Bearer " + token_factory(permissions=permissions)},
                            json={"permissions": ["read:orders", "update:orders"], "roles": ["ADMIN"]})
    assert response.status_code == status
    if status == 403:
        assert response.json["error"]["code"] == "FORBIDDEN"


def test_permissions_absent_do_not_grant_access(secured, signing_key, claims):
    claims.pop("permissions")
    token = jwt.encode(claims, signing_key, algorithm="RS256", headers={"kid": "test-key"})
    headers = {"Authorization": "Bearer " + token}
    assert secured.get("/api/test/private", headers=headers).status_code == 200
    assert secured.get("/api/test/permission", headers=headers).status_code == 403


def test_token_once_and_jwks_cached(secured, token_factory, auth_jwks):
    token = token_factory()
    with patch("app.auth.decorators.verify_decode_jwt", wraps=verify_decode_jwt) as validate:
        assert secured.get("/api/test/once", headers={"Authorization": "Bearer " + token}).status_code == 200
        assert validate.call_count == 1
    secured.get("/api/test/private", headers={"Authorization": "Bearer " + token})
    assert auth_jwks.fetch_data.call_count == 1


def test_transient_jwks_connection_failure_is_retried_once(secured, token_factory, auth_jwks):
    token = token_factory()
    key = auth_jwks.get_signing_key_from_jwt(token)
    with patch.object(auth_jwks, "get_signing_key_from_jwt", side_effect=[jwt.PyJWKClientConnectionError("temporary"), key]) as download:
        response = secured.get("/api/test/private", headers={"Authorization": "Bearer " + token})
    assert response.status_code == 200
    assert download.call_count == 2


@pytest.mark.parametrize("error,status", [
    (jwt.PyJWKClientConnectionError("provider unavailable"), 503),
    (jwt.PyJWKClientError("unknown signing key"), 401),
])
def test_jwks_errors_keep_their_http_status(secured, token_factory, auth_jwks, error, status):
    with patch.object(auth_jwks, "get_signing_key_from_jwt", side_effect=error):
        response = secured.get("/api/test/private", headers={"Authorization": "Bearer " + token_factory()})
    assert response.status_code == status
    assert "provider unavailable" not in response.text
    assert "unknown signing key" not in response.text
    if status == 401:
        assert response.headers["WWW-Authenticate"] == "Bearer"


def test_profile_sync_is_idempotent(secured, token_factory, claims):
    headers = {"Authorization": "Bearer " + token_factory()}
    first = secured.get("/api/auth/me", headers=headers)
    second = secured.get("/api/auth/me", headers={"Authorization": "Bearer " + token_factory(name="Nombre actualizado")})
    assert first.status_code == second.status_code == 200
    assert first.json["id"] == second.json["id"]
    assert second.json["full_name"] == "Nombre actualizado"
    assert second.json["email"] is None
    assert second.json["roles"] == ["ADMIN", "RECEPTIONIST"]
    with secured.application.app_context():
        assert len(db.session.execute(select(User).where(User.auth0_sub == claims["sub"])).scalars().all()) == 1


def test_concurrent_sync(secured, app, claims):
    def synchronize(_):
        with app.app_context():
            return sync_user(claims["sub"], claims["name"], claims["email"]).id
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert len(set(pool.map(synchronize, range(4)))) == 1


def test_userinfo_only_for_me_and_subject_matches(secured, token_factory, claims):
    token = token_factory(name=None)
    profile = {"sub": claims["sub"], "name": "Nombre de UserInfo"}
    with patch("common.auth.profile.urlopen", return_value=io.BytesIO(json.dumps(profile).encode())) as userinfo:
        assert secured.get("/api/test/private", headers={"Authorization": "Bearer " + token}).status_code == 200
        assert userinfo.call_count == 0
        response = secured.get("/api/auth/me", headers={"Authorization": "Bearer " + token})
        assert response.status_code == 200
        assert response.json["full_name"] == "Nombre de UserInfo"
        assert userinfo.call_count == 1
    profile["sub"] = "another-subject"
    with patch("common.auth.profile.urlopen", return_value=io.BytesIO(json.dumps(profile).encode())):
        assert secured.get("/api/auth/me", headers={"Authorization": "Bearer " + token}).status_code == 401
