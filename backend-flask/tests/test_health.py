from unittest.mock import patch

from sqlalchemy.exc import OperationalError


def test_application_factory(app):
    assert app.testing
    assert "health" in app.blueprints
    assert "sqlalchemy" in app.extensions


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json == {"status": "ok", "service": "flask", "database": "ok"}


def test_not_found(client):
    response = client.get("/api/missing")
    assert response.status_code == 404
    assert response.json["error"]["code"] == "NOT_FOUND"


def test_method_not_allowed(client):
    response = client.post("/api/health")
    assert response.status_code == 405
    assert "GET" in response.headers["Allow"]
    assert response.json["error"]["code"] == "METHOD_NOT_ALLOWED"


def test_database_unavailable(client):
    with patch("app.services.health.check_database", side_effect=OperationalError("secret", None, None)):
        response = client.get("/api/health")
    assert response.status_code == 503
    assert response.json["error"]["code"] == "SERVICE_UNAVAILABLE"
    assert "secret" not in response.text


def test_unexpected_error(client):
    with patch("app.services.health.check_database", side_effect=RuntimeError("secret")):
        response = client.get("/api/health")
    assert response.status_code == 500
    assert response.json["error"]["code"] == "INTERNAL_ERROR"
    assert "secret" not in response.text


def test_cors(client):
    response = client.get("/api/health", headers={"Origin": "http://localhost:5173"})
    assert response.headers["Access-Control-Allow-Origin"] == "http://localhost:5173"


def test_disallowed_origin(client):
    response = client.get("/api/health", headers={"Origin": "https://untrusted.invalid"})
    assert "Access-Control-Allow-Origin" not in response.headers
