from concurrent.futures import ThreadPoolExecutor

import pytest
from django.db import connection, connections
from django.test import Client, override_settings
from sqlalchemy import URL

from app import create_app
from app.extensions import db
from core.models import User
from test_support.auth import AUDIENCE, DOMAIN, ROLES_CLAIM

pytestmark = pytest.mark.django_db(transaction=True)


def test_same_access_token_and_users_table_in_both_backends(auth_jwks, token_factory, claims, monkeypatch):
    database = connection.settings_dict
    flask = create_app({
        "TESTING": True,
        "AUTH0_DOMAIN": DOMAIN, "AUTH0_AUDIENCE": AUDIENCE, "AUTH0_ROLES_CLAIM": ROLES_CLAIM,
        "SQLALCHEMY_DATABASE_URI": URL.create(
            "postgresql+psycopg", username=database["USER"], password=database["PASSWORD"],
            host=database["HOST"], port=int(database["PORT"]), database=database["NAME"],
        ),
    })
    flask.extensions["auth0_jwks"] = auth_jwks
    monkeypatch.setattr("core.auth.tokens.get_jwks_client", lambda domain: auth_jwks)
    token = token_factory()
    with override_settings(AUTH0_DOMAIN=DOMAIN, AUTH0_AUDIENCE=AUDIENCE, AUTH0_ROLES_CLAIM=ROLES_CLAIM):
        first = flask.test_client().get("/api/auth/me", headers={"Authorization": "Bearer " + token})
        second = Client().get("/api/auth/me", HTTP_AUTHORIZATION="Bearer " + token)
        assert first.status_code == second.status_code == 200
        assert first.json == second.json()
        assert User.objects.filter(auth0_sub=claims["sub"]).count() == 1

        def synchronize(index):
            try:
                if index % 2:
                    response = flask.test_client().get("/api/auth/me", headers={"Authorization": "Bearer " + token})
                    assert response.status_code == 200
                    return response.json["id"]
                response = Client().get("/api/auth/me", HTTP_AUTHORIZATION="Bearer " + token)
                assert response.status_code == 200
                return response.json()["id"]
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=4) as pool:
            assert set(pool.map(synchronize, range(8))) == {first.json["id"]}
        assert User.objects.filter(auth0_sub=claims["sub"]).count() == 1
    with flask.app_context():
        db.engine.dispose()
