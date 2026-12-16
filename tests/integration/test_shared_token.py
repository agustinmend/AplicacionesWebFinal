from concurrent.futures import ThreadPoolExecutor

import pytest
from django.db import connection, connections
from django.test import Client, override_settings
from sqlalchemy import URL

from app import create_app
from app.extensions import db
from core.models import Customer, User
from test_support.auth import AUDIENCE, DOMAIN, ROLES_CLAIM

pytestmark = pytest.mark.django_db(transaction=True)


def test_same_access_token_and_users_table_in_both_backends(auth_jwks, token_factory, claims):
    database = connection.settings_dict
    flask = create_app({
        "TESTING": True,
        "AUTH0_DOMAIN": DOMAIN, "AUTH0_AUDIENCE": AUDIENCE, "AUTH0_ROLES_CLAIM": ROLES_CLAIM,
        "SQLALCHEMY_DATABASE_URI": URL.create(
            "postgresql+psycopg", username=database["USER"], password=database["PASSWORD"],
            host=database["HOST"], port=int(database["PORT"]), database=database["NAME"],
        ),
    })
    token = token_factory(permissions=["read:customers", "create:customers", "update:customers"])
    with override_settings(AUTH0_DOMAIN=DOMAIN, AUTH0_AUDIENCE=AUDIENCE, AUTH0_ROLES_CLAIM=ROLES_CLAIM):
        first = flask.test_client().get("/api/auth/me", headers={"Authorization": "Bearer " + token})
        second = Client().get("/api/auth/me", HTTP_AUTHORIZATION="Bearer " + token)
        assert first.status_code == second.status_code == 200
        assert first.json == second.json()
        assert User.objects.filter(auth0_sub=claims["sub"]).count() == 1

        client = flask.test_client()
        headers = {"Authorization": "Bearer " + token}
        created = client.post("/api/customers", headers=headers, json={"full_name": "Cliente compartido", "phone": "70012345"})
        assert created.status_code == 201
        customer = Customer.objects.get(pk=created.json["id"])
        created_at = customer.created_at
        assert customer.full_name == created.json["full_name"]
        assert customer.user_id is None
        assert client.get(f"/api/customers/{customer.pk}", headers=headers).json == created.json
        updated = client.put(f"/api/customers/{customer.pk}", headers=headers, json={"full_name": "Cliente actualizado", "phone": "70054321"})
        assert updated.status_code == 200
        customer.refresh_from_db()
        assert customer.full_name == updated.json["full_name"]
        assert customer.created_at == created_at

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
