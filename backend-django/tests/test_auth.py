import io
import json
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from django.db import connections
from django.test import override_settings
from django.urls import path
from rest_framework.decorators import api_view
from rest_framework.response import Response

from config.urls import urlpatterns as application_urls
from core.auth import requires_auth
from common.auth.tokens import verify_decode_jwt
from core.models import User
from core.services.identity import sync_user
from test_support.auth import AUDIENCE, DOMAIN, ROLES_CLAIM

pytestmark = pytest.mark.django_db


def context(request, payload):
    return Response({"subject": payload["sub"]})


urlpatterns = [
    path("api/test/private", api_view(["GET", "POST"])(requires_auth()(context))),
    path("api/test/permission", api_view(["GET", "POST"])(requires_auth("read:orders")(context))),
    path("api/test/multiple", api_view(["GET", "POST"])(requires_auth("read:orders", "update:orders")(context))),
    path("api/test/once", api_view(["GET"])(requires_auth()(requires_auth("read:orders")(context)))),
    *application_urls,
]


@pytest.fixture
def secured(client, auth_jwks):
    with override_settings(ROOT_URLCONF=__name__, AUTH0_DOMAIN=DOMAIN, AUTH0_AUDIENCE=AUDIENCE, AUTH0_ROLES_CLAIM=ROLES_CLAIM):
        yield client


@pytest.mark.parametrize("authorization", [None, "", "Bearer", "Basic abc", "Bearer a b", "Bearer invalid.jwt.token"])
def test_invalid_authorization(secured, authorization):
    headers = {} if authorization is None else {"HTTP_AUTHORIZATION": authorization}
    response = secured.get("/api/test/private", **headers)
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


@pytest.mark.parametrize("changes", [
    {"exp": 1}, {"iss": "https://wrong.example.test/"}, {"aud": "spa-client-id"},
    {"sub": ""}, {"sub": None}, {"sub": 123},
    {"permissions": "read:orders"}, {"permissions": None}, {"permissions": {"read:orders": True}},
    {"permissions": [1]}, {ROLES_CLAIM: "ADMIN"},
])
def test_invalid_claims(secured, token_factory, changes):
    response = secured.get("/api/test/private", HTTP_AUTHORIZATION="Bearer " + token_factory(**changes))
    assert response.status_code == 401


@pytest.mark.parametrize("missing", ["exp", "sub", "iss", "aud"])
def test_required_claims(secured, signing_key, claims, missing):
    token = jwt.encode({name: value for name, value in claims.items() if name != missing}, signing_key, algorithm="RS256", headers={"kid": "test-key"})
    assert secured.get("/api/test/private", HTTP_AUTHORIZATION="Bearer " + token).status_code == 401


def test_wrong_signature_and_algorithm(secured, claims):
    other_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    for key, algorithm in [(other_key, "RS256"), ("test-only-key-which-is-at-least-32-bytes", "HS256")]:
        token = jwt.encode(claims, key, algorithm=algorithm, headers={"kid": "test-key"})
        assert secured.get("/api/test/private", HTTP_AUTHORIZATION="Bearer " + token).status_code == 401


@pytest.mark.parametrize("path,permissions,status", [
    ("private", [], 200), ("permission", ["read:orders"], 200), ("permission", [], 403),
    ("multiple", ["read:orders"], 403), ("multiple", ["read:orders", "update:orders"], 200),
])
def test_permissions(secured, token_factory, path, permissions, status):
    response = secured.post("/api/test/" + path, data=json.dumps({"permissions": ["read:orders", "update:orders"], "roles": ["ADMIN"]}),
                            content_type="application/json", HTTP_AUTHORIZATION="Bearer " + token_factory(permissions=permissions))
    assert response.status_code == status
    if status == 403:
        assert response.json()["error"]["code"] == "FORBIDDEN"


def test_permissions_absent_do_not_grant_access(secured, signing_key, claims):
    claims.pop("permissions")
    token = jwt.encode(claims, signing_key, algorithm="RS256", headers={"kid": "test-key"})
    assert secured.get("/api/test/private", HTTP_AUTHORIZATION="Bearer " + token).status_code == 200
    assert secured.get("/api/test/permission", HTTP_AUTHORIZATION="Bearer " + token).status_code == 403


def test_token_once_and_jwks_cached(secured, token_factory, auth_jwks):
    token = token_factory()
    with patch("core.auth.decorators.verify_decode_jwt", wraps=verify_decode_jwt) as validate:
        assert secured.get("/api/test/once", HTTP_AUTHORIZATION="Bearer " + token).status_code == 200
        assert validate.call_count == 1
    secured.get("/api/test/private", HTTP_AUTHORIZATION="Bearer " + token)
    assert auth_jwks.fetch_data.call_count == 1


def test_transient_jwks_connection_failure_is_retried_once(secured, token_factory, auth_jwks):
    token = token_factory()
    key = auth_jwks.get_signing_key_from_jwt(token)
    with patch.object(auth_jwks, "get_signing_key_from_jwt", side_effect=[jwt.PyJWKClientConnectionError("temporary"), key]) as download:
        response = secured.get("/api/test/private", HTTP_AUTHORIZATION="Bearer " + token)
    assert response.status_code == 200
    assert download.call_count == 2


@pytest.mark.parametrize("error,status", [
    (jwt.PyJWKClientConnectionError("provider unavailable"), 503),
    (jwt.PyJWKClientError("unknown signing key"), 401),
])
def test_jwks_errors_keep_their_http_status(secured, token_factory, auth_jwks, error, status):
    with patch.object(auth_jwks, "get_signing_key_from_jwt", side_effect=error):
        response = secured.get("/api/test/private", HTTP_AUTHORIZATION="Bearer " + token_factory())
    assert response.status_code == status
    assert b"provider unavailable" not in response.content
    assert b"unknown signing key" not in response.content
    if status == 401:
        assert response.headers["WWW-Authenticate"] == "Bearer"


def test_profile_sync_is_idempotent(secured, token_factory, claims):
    first = secured.get("/api/auth/me", HTTP_AUTHORIZATION="Bearer " + token_factory())
    second = secured.get("/api/auth/me", HTTP_AUTHORIZATION="Bearer " + token_factory(name="Nombre actualizado"))
    assert first.status_code == second.status_code == 200
    assert first.json()["id"] == second.json()["id"]
    assert second.json()["full_name"] == "Nombre actualizado"
    assert second.json()["email"] is None
    assert second.json()["roles"] == ["ADMIN", "RECEPTIONIST"]
    assert User.objects.filter(auth0_sub=claims["sub"]).count() == 1


@pytest.mark.django_db(transaction=True)
def test_concurrent_sync(secured, claims):
    def synchronize(_):
        try:
            return sync_user(claims["sub"], claims["name"], claims["email"]).id
        finally:
            connections.close_all()
    with ThreadPoolExecutor(max_workers=4) as pool:
        assert len(set(pool.map(synchronize, range(4)))) == 1


def test_userinfo_only_for_me_and_subject_matches(secured, token_factory, claims):
    token = token_factory(name=None)
    profile = {"sub": claims["sub"], "name": "Nombre de UserInfo"}
    with patch("common.auth.profile.urlopen", return_value=io.BytesIO(json.dumps(profile).encode())) as userinfo:
        assert secured.get("/api/test/private", HTTP_AUTHORIZATION="Bearer " + token).status_code == 200
        assert userinfo.call_count == 0
        response = secured.get("/api/auth/me", HTTP_AUTHORIZATION="Bearer " + token)
        assert response.status_code == 200
        assert response.json()["full_name"] == "Nombre de UserInfo"
        assert userinfo.call_count == 1
    profile["sub"] = "another-subject"
    with patch("common.auth.profile.urlopen", return_value=io.BytesIO(json.dumps(profile).encode())):
        assert secured.get("/api/auth/me", HTTP_AUTHORIZATION="Bearer " + token).status_code == 401


def test_admin_session_does_not_authorize_api(secured):
    from django.contrib.auth.models import User as AdminUser
    admin = AdminUser.objects.create_user(username="test-admin", password="test-only-password", is_staff=True)
    secured.force_login(admin)
    assert secured.get("/api/auth/me").status_code == 401
    assert secured.get("/admin/").status_code == 200
