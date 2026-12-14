from unittest.mock import patch

import pytest
from django.db import OperationalError

pytestmark = pytest.mark.django_db


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "django", "database": "ok"}


def test_not_found(client):
    response = client.get("/api/missing")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "NOT_FOUND"


def test_method_not_allowed(client):
    response = client.post("/api/health")
    assert response.status_code == 405
    assert "GET" in response.headers["Allow"]
    assert response.json()["error"]["code"] == "METHOD_NOT_ALLOWED"


@pytest.mark.parametrize("error,status,code", [
    (OperationalError("secret"), 503, "SERVICE_UNAVAILABLE"),
    (RuntimeError("secret"), 500, "INTERNAL_ERROR"),
])
def test_errors_do_not_expose_details(client, error, status, code):
    with patch("core.services.health.check_database", side_effect=error):
        response = client.get("/api/health")
    assert response.status_code == status
    assert response.json()["error"]["code"] == code
    assert b"secret" not in response.content


def test_cors(client):
    response = client.get("/api/health", HTTP_ORIGIN="http://localhost:5173")
    assert response.headers["Access-Control-Allow-Origin"] == "http://localhost:5173"


def test_disallowed_origin(client):
    response = client.get("/api/health", HTTP_ORIGIN="https://untrusted.invalid")
    assert "Access-Control-Allow-Origin" not in response.headers
