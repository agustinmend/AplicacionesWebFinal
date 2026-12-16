from datetime import datetime, timedelta, timezone
from unittest.mock import patch

import pytest
from sqlalchemy import delete, event, select
from sqlalchemy.orm import scoped_session, sessionmaker

from app.extensions import db
from app.models.promotion import Promotion
from app.models.user import User
from app.services import promotion_rules, promotions as promotion_service
from app.services.errors import ValidationError
from test_support.auth import AUDIENCE, DOMAIN, ROLES_CLAIM

NOW = datetime(2026, 12, 20, 12, tzinfo=timezone.utc)
PERMISSIONS = ["read:promotions", "create:promotions", "update:promotions"]


@pytest.fixture
def promotions(app, auth_jwks, monkeypatch):
    app.config.update(AUTH0_DOMAIN=DOMAIN, AUTH0_AUDIENCE=AUDIENCE, AUTH0_ROLES_CLAIM=ROLES_CLAIM)
    monkeypatch.setattr(promotion_rules, "current_time", lambda: NOW)
    with app.app_context():
        connection = db.engine.connect()
    transaction = connection.begin()
    connection.execute(delete(Promotion))
    original_session = db.session
    db.session = scoped_session(sessionmaker(bind=connection, join_transaction_mode="create_savepoint"))
    try:
        yield app.test_client(), connection
    finally:
        db.session.remove()
        db.session = original_session
        transaction.rollback()
        connection.close()


@pytest.fixture
def headers(token_factory):
    return {"Authorization": "Bearer " + token_factory(permissions=PERMISSIONS)}


def promotion_data(**values):
    return {"name": "Navidad", "discount_type": "PERCENTAGE", "discount_value": "10", "starts_at": (NOW - timedelta(days=1)).isoformat(), "ends_at": (NOW + timedelta(days=1)).isoformat(), **values}


def save(promotions, headers, **values):
    response = promotions[0].post("/api/promotions", headers=headers, json=promotion_data(**values))
    assert response.status_code == 201, response.json
    return response.json


@pytest.mark.parametrize("kind,value", [("PERCENTAGE", "10"), ("FIXED", "150")])
def test_create_promotion_and_authenticated_author(promotions, headers, claims, kind, value):
    client, connection = promotions
    created = save(promotions, headers, name=" Navidad ", discount_type=kind, discount_value=value)
    assert set(created) == {"id", "name", "description", "discount_type", "discount_value", "starts_at", "ends_at", "is_active", "created_by_id", "is_current"}
    assert created["name"] == "Navidad"
    assert created["discount_value"] == value + ".00"
    assert created["is_active"] is True and created["is_current"] is True
    assert created["created_by_id"] == connection.execute(select(User.id).where(User.auth0_sub == claims["sub"])).scalar_one()
    assert client.get(f"/api/promotions/{created['id']}", headers=headers).json == created
    assert save(promotions, headers)["id"] != created["id"]


@pytest.mark.parametrize("field,value", [
    ("name", " "), ("name", None), ("name", 10), ("name", "a" * 151), ("discount_type", "other"),
    ("discount_type", []), ("discount_value", "0"), ("discount_value", "-1"), ("discount_value", "0.001"),
    ("discount_value", "100.01"), ("discount_value", "NaN"), ("discount_value", "Infinity"), ("discount_value", True),
    ("starts_at", "invalid"), ("starts_at", "2026-12-20T12:00:00"), ("starts_at", "2026-12-20"),
    ("starts_at", 123), ("ends_at", None), ("ends_at", "2026-12-19T12:00:00Z"),
    ("ends_at", "2026-12-18T12:00:00Z"), ("is_active", "false"), ("is_active", 1),
    ("id", 1), ("created_by_id", 1), ("is_current", True), ("status", "CURRENT"),
])
def test_invalid_promotions_do_not_persist(promotions, headers, field, value):
    client, connection = promotions
    response = client.post("/api/promotions", headers=headers, json=promotion_data(**{field: value}))
    assert response.status_code == 400
    assert field in response.json["error"]["fields"]
    assert connection.execute(select(Promotion.id)).all() == []


@pytest.mark.parametrize("body", [[], "text", 5, None])
def test_invalid_json_bodies(promotions, headers, body):
    assert promotions[0].post("/api/promotions", headers=headers, json=body).status_code == 400


def test_update_status_immutable_author_and_no_deletion(promotions, headers, token_factory):
    client, connection = promotions
    created = save(promotions, headers)
    editor = {"Authorization": "Bearer " + token_factory(sub="other-promotion-editor|user", permissions=["update:promotions"])}
    updated = client.put(f"/api/promotions/{created['id']}", headers=editor, json={"name": "Otro nombre", "discount_type": "FIXED", "discount_value": "150"})
    assert updated.status_code == 200
    assert updated.json["created_by_id"] == created["created_by_id"]
    assert updated.json["discount_value"] == "150.00"
    for values in [{"created_by_id": 999}, {"id": 999}, {"ends_at": created["starts_at"]}]:
        assert client.put(f"/api/promotions/{created['id']}", headers=editor, json=values).status_code == 400
    row = connection.execute(select(Promotion.__table__).where(Promotion.id == created["id"])).one()
    assert row.name == "Otro nombre" and row.ends_at > row.starts_at
    for active in [False, True]:
        result = client.patch(f"/api/promotions/{created['id']}/status", headers=editor, json={"is_active": active})
        assert result.status_code == 200 and result.json["is_current"] is active
    for body in [{}, {"is_active": "false"}, {"is_active": False, "discount_value": "1"}]:
        assert client.patch(f"/api/promotions/{created['id']}/status", headers=editor, json=body).status_code == 400
    assert client.delete(f"/api/promotions/{created['id']}", headers=headers).status_code == 405
    assert client.get("/api/promotions/9223372036854775808", headers=headers).status_code == 404
    assert client.put("/api/promotions/9223372036854775807", headers=editor, json={"name": "No existe"}).status_code == 404


def test_validity_filters_and_reception_scope_use_one_reference(promotions, headers, token_factory, monkeypatch):
    client, connection = promotions
    current = save(promotions, headers, starts_at=NOW.isoformat())
    second_current = save(promotions, headers, name="Segunda vigente")
    future = save(promotions, headers, starts_at=(NOW + timedelta(hours=1)).isoformat())
    expired = save(promotions, headers, starts_at=(NOW - timedelta(days=2)).isoformat(), ends_at=NOW.isoformat())
    inactive = save(promotions, headers, is_active=False)
    reception = {"Authorization": "Bearer " + token_factory(permissions=["read:promotions"])}
    result = client.get("/api/promotions?is_current=false", headers=reception).json
    assert {item["id"] for item in result["items"]} == {current["id"], second_current["id"]}
    for promotion in [future, expired, inactive]:
        assert client.get(f"/api/promotions/{promotion['id']}", headers=reception).status_code == 404
    assert client.get("/api/promotions", headers=headers).json["pagination"]["total"] == 5
    assert client.get("/api/promotions?is_current=false", headers=headers).json["pagination"]["total"] == 3
    assert client.get("/api/promotions?is_active=false", headers=headers).json["items"] == [inactive]
    assert client.get("/api/promotions?is_active=false", headers=reception).json["items"] == []
    monkeypatch.setattr(promotion_rules, "current_time", lambda: NOW + timedelta(days=3))
    assert client.get("/api/promotions", headers=reception).json["items"] == []
    assert connection.execute(select(Promotion.is_active).where(Promotion.id == current["id"])).scalar_one() is True


def test_equivalent_timezones_are_normalized_to_utc(promotions, headers):
    created = save(promotions, headers, starts_at="2026-12-20T08:00:00-04:00", ends_at="2026-12-21T13:00:00+01:00")
    assert created["starts_at"] == "2026-12-20T12:00:00Z"
    assert created["ends_at"] == "2026-12-21T12:00:00Z"
    assert created["is_current"] is True


def test_sql_pagination_search_type_and_stable_order(promotions, headers):
    client, connection = promotions
    created = [save(promotions, headers, name="Promoción clásica", discount_type="FIXED") for _ in range(5)]
    save(promotions, headers, name="Otra", discount_type="PERCENTAGE")
    statements = []

    def capture(connection, cursor, statement, parameters, context, executemany):
        statements.append(statement)

    event.listen(connection, "before_cursor_execute", capture)
    try:
        response = client.get("/api/promotions?search=CLÁSICA&discount_type=FIXED&is_current=true&page=2&limit=2", headers=headers)
    finally:
        event.remove(connection, "before_cursor_execute", capture)
    assert [item["id"] for item in response.json["items"]] == [item["id"] for item in created[2:4]]
    assert response.json["pagination"] == {"page": 2, "limit": 2, "total": 5, "total_pages": 3}
    selects = [statement for statement in statements if statement.lstrip().startswith("SELECT")]
    assert len(selects) == 2 and "LIMIT" in selects[1] and "OFFSET" in selects[1]
    assert "starts_at" in selects[1] and "ends_at" in selects[1]
    literal = save(promotions, headers, name="100%_real")
    assert client.get("/api/promotions?search=%25_", headers=headers).json["items"] == [literal]
    assert client.get("/api/promotions?search=inexistente", headers=headers).json["items"] == []
    assert client.get("/api/promotions?page=99", headers=headers).json["items"] == []


@pytest.mark.parametrize("sort_by", ["name", "starts_at", "ends_at"])
@pytest.mark.parametrize("sort_order", ["asc", "desc"])
def test_server_sorting(promotions, headers, sort_by, sort_order):
    created = [save(promotions, headers, name=name, starts_at=(NOW - timedelta(days=days)).isoformat(), ends_at=(NOW + timedelta(days=days)).isoformat()) for name, days in [("Zeta", 3), ("Ana", 1), ("Luis", 2)]]
    expected = sorted(created, key=lambda item: item[sort_by], reverse=sort_order == "desc")
    assert promotions[0].get(f"/api/promotions?sort_by={sort_by}&sort_order={sort_order}", headers=headers).json["items"] == expected


@pytest.mark.parametrize("query", ["page=0", "limit=101", "limit=1.5", "sort_by=created_by_id", "sort_order=other", "discount_type=other", "is_active=yes", "is_current=1"])
def test_invalid_list_parameters(promotions, headers, query):
    assert promotions[0].get("/api/promotions?" + query, headers=headers).status_code == 400


@pytest.mark.parametrize("method,path,permission", [
    ("get", "/api/promotions", "read:promotions"), ("get", "/api/promotions/1", "read:promotions"),
    ("post", "/api/promotions", "create:promotions"), ("put", "/api/promotions/1", "update:promotions"),
    ("patch", "/api/promotions/1/status", "update:promotions"),
])
def test_endpoints_enforce_decorators_before_services(promotions, token_factory, method, path, permission):
    client, _ = promotions
    request = getattr(client, method)
    assert request(path).status_code == 401
    headers = {"Authorization": "Bearer " + token_factory(permissions=["read:promotions"] if permission != "read:promotions" else [])}
    with patch("app.api.promotions.promotion_service.list_promotions") as service:
        assert request(path, headers=headers, json={"permissions": PERMISSIONS}).status_code == 403
        service.assert_not_called()


def test_responsible_identity_must_exist_in_service(promotions):
    client, _ = promotions
    with client.application.app_context(), pytest.raises(ValidationError, match="identidad"):
        promotion_service.create_promotion(promotion_data(), 9223372036854775807)
