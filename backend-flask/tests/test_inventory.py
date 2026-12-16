from decimal import Decimal
from unittest.mock import patch

import pytest
from sqlalchemy import delete, event, insert, select, update
from sqlalchemy.orm import scoped_session, sessionmaker

from app.extensions import db
from app.models.branch import Branch
from app.models.inventory import Inventory
from app.models.inventory_movement import InventoryMovement
from app.models.product import Product
from app.models.product_category import ProductCategory
from app.models.user import User
from app.repositories import inventory_movements as movement_repository
from test_support.auth import AUDIENCE, DOMAIN, ROLES_CLAIM

PERMISSIONS = ["read:inventory", "create:inventory-movements", "update:inventory", "read:products", "read:costs"]


@pytest.fixture
def stock(app, auth_jwks):
    app.config.update(AUTH0_DOMAIN=DOMAIN, AUTH0_AUDIENCE=AUDIENCE, AUTH0_ROLES_CLAIM=ROLES_CLAIM)
    with app.app_context():
        connection = db.engine.connect()
    transaction = connection.begin()
    connection.execute(delete(InventoryMovement))
    connection.execute(delete(Inventory))
    category_id = connection.execute(select(ProductCategory.id).order_by(ProductCategory.id)).scalars().first()
    product_id = connection.execute(insert(Product).values(category_id=category_id, name="Montura de inventario", cost=Decimal("10"), sale_price=Decimal("20"), tracks_stock=True).returning(Product.id)).scalar_one()
    branch_id = connection.execute(select(Branch.id).order_by(Branch.id)).scalars().first()
    other_id = connection.execute(insert(Branch).values(name="Otra sucursal de prueba", address="Demostración").returning(Branch.id)).scalar_one()
    original_session = db.session
    db.session = scoped_session(sessionmaker(bind=connection, join_transaction_mode="create_savepoint"))
    try:
        yield app.test_client(), connection, {"product_id": product_id, "branch_id": branch_id}, other_id
    finally:
        db.session.remove()
        db.session = original_session
        transaction.rollback()
        connection.close()


@pytest.fixture
def headers(token_factory):
    return {"Authorization": "Bearer " + token_factory(permissions=PERMISSIONS)}


def entry(stock, headers, **values):
    response = stock[0].post("/api/inventory/entries", headers=headers, json={**stock[2], "quantity": 20, "unit_cost": "45", **values})
    assert response.status_code == 201, response.json
    return response.json


def minimum(stock, headers, **values):
    response = stock[0].put("/api/inventory/minimum-stock", headers=headers, json={**stock[2], "minimum_stock": 5, **values})
    assert response.status_code == 200, response.json
    return response.json


@pytest.mark.parametrize("defective,available", [(0, 20), (3, 17), (20, 0)])
def test_first_entry_defective_units_and_audit(stock, headers, claims, defective, available):
    client, connection, ids, _ = stock
    result = entry(stock, headers, defective_quantity=defective)
    assert result["inventory"]["available_quantity"] == available
    assert result["inventory"]["defective_quantity"] == defective
    assert result["inventory"]["reserved_quantity"] == 0
    assert [row["movement_type"] for row in result["movements"]] == (["ENTRY", "DEFECT"] if defective else ["ENTRY"])
    user_id = connection.execute(select(User.id).where(User.auth0_sub == claims["sub"])).scalar_one()
    for movement in result["movements"]:
        assert movement["performed_by_id"] == user_id and movement["from_reserved"] is False
        assert movement["unit_cost"] == "45.00" and movement["created_at"].endswith("Z")
    product = connection.execute(select(Product.cost, Product.sale_price).where(Product.id == ids["product_id"])).one()
    assert product.cost == Decimal("10") and product.sale_price == Decimal("20")
    assert client.get(f"/api/inventory/{result['inventory']['id']}", headers=headers).json == result["inventory"]


def test_entries_existing_row_and_independent_branches(stock, headers):
    first = entry(stock, headers, quantity=5)
    second = entry(stock, headers, quantity=3)
    other = entry(stock, headers, branch_id=stock[3], quantity=9)
    assert first["inventory"]["id"] == second["inventory"]["id"]
    assert second["inventory"]["available_quantity"] == 8 and other["inventory"]["available_quantity"] == 9
    assert stock[1].execute(select(Inventory.id)).scalars().all() == [first["inventory"]["id"], other["inventory"]["id"]]


@pytest.mark.parametrize("field,value,status", [
    ("quantity", 0, 422), ("quantity", -1, 422), ("quantity", True, 422), ("quantity", 1.5, 422),
    ("defective_quantity", -1, 422), ("defective_quantity", 21, 422), ("unit_cost", "-1", 400), ("unit_cost", "NaN", 400),
    ("unit_cost", True, 400), ("product_id", 9223372036854775807, 404), ("branch_id", 9223372036854775807, 404),
    ("performed_by_id", 1, 400), ("created_at", "2026-01-01T00:00:00Z", 400), ("from_reserved", True, 400),
])
def test_invalid_entries_do_not_create_inventory(stock, headers, field, value, status):
    client, connection, ids, _ = stock
    response = client.post("/api/inventory/entries", headers=headers, json={**ids, "quantity": 20, "unit_cost": "45", field: value})
    assert response.status_code == status, response.json
    assert connection.execute(select(Inventory.id)).all() == []
    assert connection.execute(select(InventoryMovement.id)).all() == []


def test_nontracked_product_rejected_and_missing_inventory_has_no_stock(stock, headers):
    client, connection, ids, _ = stock
    body = {**ids, "movement_type": "LOSS", "quantity": 1, "reason": "Pérdida"}
    assert client.post("/api/inventory/adjustments", headers=headers, json=body).status_code == 409
    connection.execute(update(Product).where(Product.id == ids["product_id"]).values(tracks_stock=False))
    assert client.post("/api/inventory/entries", headers=headers, json={**ids, "quantity": 1, "unit_cost": "0"}).status_code == 422
    assert client.put("/api/inventory/minimum-stock", headers=headers, json={**ids, "minimum_stock": 0}).status_code == 422


def test_rn09_adjustments_exclude_stock_and_keep_historical_cost(stock, headers):
    client, connection, ids, _ = stock
    inventory_id = entry(stock, headers, quantity=8)["inventory"]["id"]
    connection.execute(update(Inventory).where(Inventory.id == inventory_id).values(reserved_quantity=2))
    for kind, expected_available, expected_defective in [("DEFECT", 6, 2), ("LOSS", 4, 2)]:
        result = client.post("/api/inventory/adjustments", headers=headers, json={**ids, "movement_type": kind, "quantity": 2, "reason": " Motivo registrado "})
        assert result.status_code == 201, result.json
        assert result.json["inventory"]["available_quantity"] == expected_available
        assert result.json["inventory"]["defective_quantity"] == expected_defective
        assert result.json["inventory"]["reserved_quantity"] == 2
        assert result.json["movements"][0]["unit_cost"] == "10.00"
        assert result.json["movements"][0]["total_cost"] == "20.00"
        assert result.json["movements"][0]["reason"] == "Motivo registrado"
    connection.execute(update(Product).where(Product.id == ids["product_id"]).values(cost=Decimal("99")))
    history = client.get("/api/inventory/movements?movement_type=LOSS", headers=headers).json["items"]
    assert history[0]["unit_cost"] == "10.00" and history[0]["total_cost"] == "20.00"


@pytest.mark.parametrize("changes,status", [
    ({"quantity": 6}, 409), ({"quantity": 0}, 422), ({"quantity": -1}, 422),
    ({"movement_type": "RESERVE"}, 400), ({"movement_type": "RELEASE"}, 400), ({"movement_type": "EXIT"}, 400),
    ({"reason": " "}, 400), ({"unit_cost": "1"}, 400), ({"from_reserved": True}, 400),
])
def test_invalid_adjustments_leave_balance_unchanged(stock, headers, changes, status):
    client, connection, ids, _ = stock
    inventory_id = entry(stock, headers, quantity=5)["inventory"]["id"]
    response = client.post("/api/inventory/adjustments", headers=headers, json={**ids, "movement_type": "LOSS", "quantity": 1, "reason": "Motivo", **changes})
    assert response.status_code == status
    assert connection.execute(select(Inventory.available_quantity).where(Inventory.id == inventory_id)).scalar_one() == 5
    assert len(connection.execute(select(InventoryMovement.id)).all()) == 1


@pytest.mark.parametrize("existing", [False, True])
def test_transaction_rolls_back_even_after_first_movement_is_flushed(stock, headers, existing):
    client, connection, ids, _ = stock
    if existing:
        entry(stock, headers, quantity=5)
    original = movement_repository.add_movement
    calls = 0

    def fail_second(*args, **kwargs):
        nonlocal calls
        calls += 1
        if calls == 2:
            raise RuntimeError("Fallo de prueba después de registrar ENTRY")
        movement = original(*args, **kwargs)
        db.session.flush()
        return movement

    with patch.object(movement_repository, "add_movement", side_effect=fail_second):
        response = client.post("/api/inventory/entries", headers=headers, json={**ids, "quantity": 20, "defective_quantity": 3, "unit_cost": "45"})
    assert response.status_code == 500
    assert connection.execute(select(Inventory.available_quantity)).scalars().all() == ([5] if existing else [])
    assert len(connection.execute(select(InventoryMovement.id)).all()) == (1 if existing else 0)


def test_rn10_minimum_changes_no_balances_or_movements_and_refreshes_threshold(stock, headers):
    client, connection, ids, _ = stock
    configured = minimum(stock, headers)
    assert configured["is_low_stock"] and configured["available_quantity"] == 0
    assert connection.execute(select(InventoryMovement.id)).all() == []
    assert entry(stock, headers, quantity=5)["inventory"]["is_low_stock"] is True
    assert entry(stock, headers, quantity=1)["inventory"]["is_low_stock"] is False
    assert minimum(stock, headers, minimum_stock=6)["is_low_stock"] is True
    other = minimum(stock, headers, branch_id=stock[3], minimum_stock=2)
    assert other["minimum_stock"] == 2
    adjusted = client.post("/api/inventory/adjustments", headers=headers, json={**ids, "movement_type": "LOSS", "quantity": 2, "reason": "Pérdida"}).json
    assert adjusted["inventory"]["is_low_stock"] is True
    assert minimum(stock, headers, minimum_stock=0)["available_quantity"] == 4
    assert client.put("/api/inventory/minimum-stock", headers=headers, json={**ids, "minimum_stock": -1}).status_code == 422


def test_reception_cost_protection_and_product_availability(stock, headers, token_factory):
    client, connection, ids, _ = stock
    inventory_id = entry(stock, headers, quantity=5, defective_quantity=2)["inventory"]["id"]
    reception = {"Authorization": "Bearer " + token_factory(permissions=["read:inventory", "read:products"])}
    row = client.get(f"/api/inventory/{inventory_id}", headers=reception).json
    assert "cost" not in row and row["available_quantity"] == 3
    assert client.get("/api/inventory/movements", headers=reception).status_code == 403
    blind = {"Authorization": "Bearer " + token_factory(permissions=["create:inventory-movements"])}
    history = client.get("/api/inventory/movements", headers=blind).json["items"]
    assert all("unit_cost" not in item and "total_cost" not in item for item in history)
    adjusted = client.post("/api/inventory/adjustments", headers=blind, json={**ids, "movement_type": "LOSS", "quantity": 1, "reason": "Motivo"})
    assert adjusted.status_code == 201 and "unit_cost" not in adjusted.json["movements"][0]
    detail = client.get(f"/api/products/{ids['product_id']}?branch_id={ids['branch_id']}", headers=reception).json
    assert detail["availability"] == {"branch_id": ids["branch_id"], "available_quantity": 2} and "cost" not in detail
    detail = client.get(f"/api/products/{ids['product_id']}?branch_id={stock[3]}", headers=reception).json
    assert detail["availability"]["available_quantity"] == 0
    connection.execute(update(Product).where(Product.id == ids["product_id"]).values(tracks_stock=False))
    detail = client.get(f"/api/products/{ids['product_id']}?branch_id={ids['branch_id']}", headers=reception).json
    assert detail["availability"]["available_quantity"] is None


def test_inventory_and_movement_queries_are_paginated_and_filtered_in_sql(stock, headers):
    client, connection, ids, _ = stock
    first = entry(stock, headers, quantity=5)["inventory"]
    entry(stock, headers, branch_id=stock[3], quantity=8)
    statements = []

    def capture(connection, cursor, statement, parameters, context, executemany):
        statements.append(statement)

    event.listen(connection, "before_cursor_execute", capture)
    try:
        result = client.get(f"/api/inventory?search=MONTURA&branch_id={ids['branch_id']}&category_id={first['category_id']}&low_stock=false&page=1&limit=1", headers=headers).json
    finally:
        event.remove(connection, "before_cursor_execute", capture)
    assert result["items"] == [first]
    selects = [sql for sql in statements if sql.lstrip().startswith("SELECT")]
    assert len(selects) == 2 and "LIMIT" in selects[1]
    history = client.get(f"/api/inventory/movements?product_id={ids['product_id']}&branch_id={ids['branch_id']}&movement_type=ENTRY&starts_at=2020-01-01T00:00:00Z&ends_at=2099-01-01T00:00:00Z&limit=1", headers=headers).json
    assert history["pagination"]["total"] == 1 and history["items"][0]["quantity"] == 5
    assert client.get("/api/products?tracks_stock=false", headers=headers).status_code == 200
    assert client.get("/api/products?tracks_stock=invalid", headers=headers).status_code == 400


@pytest.mark.parametrize("path", ["/api/inventory?limit=101", "/api/inventory?low_stock=yes", "/api/inventory?sort_by=unit_cost", "/api/inventory/movements?sort_by=unit_cost", "/api/inventory/movements?starts_at=2026-01-01", "/api/inventory/movements?movement_type=UNKNOWN"])
def test_invalid_queries(stock, headers, path):
    assert stock[0].get(path, headers=headers).status_code == 400


@pytest.mark.parametrize("sort_by", ["product_name", "branch_name", "available_quantity", "reserved_quantity", "defective_quantity", "minimum_stock"])
@pytest.mark.parametrize("sort_order", ["asc", "desc"])
def test_stable_server_order_and_second_page(stock, headers, sort_by, sort_order):
    first = entry(stock, headers, quantity=3)["inventory"]
    second = entry(stock, headers, branch_id=stock[3], quantity=8)["inventory"]
    ordered = sorted([first, second], key=lambda row: (row[sort_by], row["id"]), reverse=sort_order == "desc")
    response = stock[0].get(f"/api/inventory?sort_by={sort_by}&sort_order={sort_order}&page=2&limit=1", headers=headers)
    assert response.json["items"] == [ordered[1]]
    assert response.json["pagination"] == {"page": 2, "limit": 1, "total": 2, "total_pages": 2}


def test_product_list_availability_is_batched_and_low_stock_filter_is_dynamic(stock, headers):
    client, connection, ids, _ = stock
    minimum(stock, headers, minimum_stock=5)
    entry(stock, headers, quantity=5)
    assert client.get("/api/inventory?low_stock=true", headers=headers).json["pagination"]["total"] == 1
    entry(stock, headers, quantity=1)
    assert client.get("/api/inventory?low_stock=true", headers=headers).json["items"] == []
    statements = []

    def capture(connection, cursor, statement, parameters, context, executemany):
        statements.append(statement)

    event.listen(connection, "before_cursor_execute", capture)
    try:
        response = client.get(f"/api/products?search=Montura%20de%20inventario&branch_id={ids['branch_id']}", headers=headers)
    finally:
        event.remove(connection, "before_cursor_execute", capture)
    product = next(item for item in response.json["items"] if item["id"] == ids["product_id"])
    assert product["availability"]["available_quantity"] == 6
    assert len([sql for sql in statements if sql.lstrip().startswith("SELECT")]) == 4


@pytest.mark.parametrize("method,path,permission", [
    ("get", "/api/branches", "read:inventory"), ("get", "/api/inventory", "read:inventory"), ("get", "/api/inventory/1", "read:inventory"),
    ("get", "/api/inventory/movements", "create:inventory-movements"), ("post", "/api/inventory/entries", "create:inventory-movements"),
    ("post", "/api/inventory/adjustments", "create:inventory-movements"), ("put", "/api/inventory/minimum-stock", "update:inventory"),
])
def test_requires_auth_for_every_inventory_operation(stock, token_factory, method, path, permission):
    request = getattr(stock[0], method)
    assert request(path).status_code == 401
    headers = {"Authorization": "Bearer " + token_factory(permissions=["read:inventory"] if permission != "read:inventory" else [])}
    assert request(path, headers=headers, json={"permissions": PERMISSIONS}).status_code == 403
