from decimal import Decimal
from unittest.mock import patch

import pytest
from sqlalchemy import delete, event, select, update
from sqlalchemy.orm import scoped_session, sessionmaker

from app.extensions import db
from app.auth import check_permissions
from app.models.commercial_policy import CommercialPolicy
from app.models.product import Product
from app.models.product_category import ProductCategory
from app.models.user import User
from app.models.inventory import Inventory
from app.models.inventory_movement import InventoryMovement
from test_support.auth import AUDIENCE, DOMAIN, ROLES_CLAIM

PERMISSIONS = ["read:products", "create:products", "update:products", "update:prices", "read:costs", "read:policies", "update:policies"]
POLICY = {"default_markup_percentage": "30.00", "receptionist_sale_limit": "1000.00", "receptionist_max_discount": "20.00", "minimum_deposit_percentage": "50.00"}


@pytest.fixture
def catalog(app, auth_jwks):
    app.config.update(AUTH0_DOMAIN=DOMAIN, AUTH0_AUDIENCE=AUDIENCE, AUTH0_ROLES_CLAIM=ROLES_CLAIM)
    with app.app_context():
        connection = db.engine.connect()
    transaction = connection.begin()
    connection.execute(delete(InventoryMovement))
    connection.execute(delete(Inventory))
    connection.execute(delete(Product))
    connection.execute(update(CommercialPolicy).values(**POLICY, updated_by_id=None))
    category_id = connection.execute(select(ProductCategory.id).order_by(ProductCategory.id)).scalars().first()
    original_session = db.session
    db.session = scoped_session(sessionmaker(bind=connection, join_transaction_mode="create_savepoint"))
    try:
        yield app.test_client(), connection, category_id
    finally:
        db.session.remove()
        db.session = original_session
        transaction.rollback()
        connection.close()


@pytest.fixture
def headers(token_factory):
    return {"Authorization": "Bearer " + token_factory(permissions=PERMISSIONS)}


def product_data(default_category_id, **values):
    return {"name": "Montura", "category_id": default_category_id, "cost": "200", "sale_price": "260", "tracks_stock": True, **values}


def save(catalog, headers, **values):
    client, _, category_id = catalog
    response = client.post("/api/products", headers=headers, json=product_data(category_id, **values))
    assert response.status_code == 201, response.json
    return response.json


def test_categories_and_product_crud(catalog, headers):
    client, connection, category_id = catalog
    categories = client.get("/api/product-categories", headers=headers).json
    assert {row["name"] for row in categories} == {"Monturas", "Lentes", "Accesorios", "Materiales", "Tratamientos", "Servicios"}
    product = save(catalog, headers, name="  Montura clásica  ", brand=" Marca ", material="Acetato", color="Azul", size="M", description="Descripción", image_url="https://example.test/image.jpg")
    assert product["name"] == "Montura clásica" and product["brand"] == "Marca"
    assert product["cost"] == "200.00" and product["sale_price"] == "260.00"
    assert product["category_name"] and product["updated_at"].endswith("Z")
    assert client.get(f"/api/products/{product['id']}", headers=headers).json == product
    response = client.put(f"/api/products/{product['id']}", headers=headers, json={"name": "Otro nombre", "sale_price": "150", "requires_manufacturing": True})
    assert response.status_code == 200
    assert response.json["sale_price"] == "150.00"
    assert response.json["requires_manufacturing"] is True
    assert connection.execute(select(Product.cost).where(Product.id == product["id"])).scalar_one() == Decimal("200")
    assert save(catalog, headers, name="Otro nombre")["id"] != product["id"]
    assert client.delete(f"/api/products/{product['id']}", headers=headers).status_code == 405


@pytest.mark.parametrize("field,value", [
    ("name", " "), ("name", 7), ("name", "a" * 151), ("category_id", 999999999), ("category_id", True),
    ("cost", "-1"), ("cost", "NaN"), ("cost", True), ("sale_price", "-1"), ("sale_price", "Infinity"), ("sale_price", "10000000000"),
    ("brand", "a" * 101), ("material", []), ("color", "a" * 51), ("size", "a" * 51),
    ("image_url", "javascript:alert(1)"), ("image_url", "https://user:pass@example.test/a"), ("image_url", "https://example.test:bad/a"),
    ("tracks_stock", "true"), ("requires_prescription", 1), ("is_active", None), ("stock", 10), ("id", 1),
])
def test_invalid_products_do_not_persist(catalog, headers, field, value):
    client, connection, category_id = catalog
    response = client.post("/api/products", headers=headers, json=product_data(category_id, **{field: value}))
    assert response.status_code == 400
    assert field in response.json["error"]["fields"]
    assert connection.execute(select(Product.id)).all() == []


@pytest.mark.parametrize("body", [[], "text", 5, {}, None])
def test_invalid_bodies(catalog, headers, body):
    client, _, _ = catalog
    assert client.post("/api/products", headers=headers, json=body).status_code == 400


def test_reception_only_reads_active_products_without_costs(catalog, headers, token_factory):
    client, _, _ = catalog
    active = save(catalog, headers)
    inactive = save(catalog, headers, is_active=False)
    reception = {"Authorization": "Bearer " + token_factory(permissions=["read:products"])}
    response = client.get("/api/products?is_active=false", headers=reception)
    assert [row["id"] for row in response.json["items"]] == [active["id"]]
    assert "cost" not in response.json["items"][0]
    detail = client.get(f"/api/products/{active['id']}", headers=reception).json
    assert "cost" not in detail and "estimated_profit" not in detail and "stock" not in detail
    assert client.get(f"/api/products/{inactive['id']}", headers=reception).status_code == 404
    assert client.get("/api/products", headers=headers).json["pagination"]["total"] == 2
    assert client.put(f"/api/products/{active['id']}", headers=reception, json={"name": "Intrusión"}).status_code == 403
    assert client.patch(f"/api/products/{active['id']}/status", headers=reception, json={"is_active": False}).status_code == 403


def test_separate_price_and_cost_permissions(catalog, headers, token_factory):
    client, connection, category_id = catalog
    only_create = {"Authorization": "Bearer " + token_factory(permissions=["create:products"])}
    assert client.post("/api/products", headers=only_create, json=product_data(category_id)).status_code == 403
    blind_writer = {"Authorization": "Bearer " + token_factory(permissions=["create:products", "update:products", "update:prices"])}
    response = client.post("/api/products", headers=blind_writer, json=product_data(category_id))
    assert response.status_code == 201 and "cost" not in response.json
    identifier = response.json["id"]
    editor = {"Authorization": "Bearer " + token_factory(permissions=["update:products"])}
    renamed = client.put(f"/api/products/{identifier}", headers=editor, json={"name": "Nuevo nombre"})
    assert renamed.status_code == 200 and "cost" not in renamed.json
    for field in ["cost", "sale_price"]:
        assert client.put(f"/api/products/{identifier}", headers=editor, json={field: "1"}).status_code == 403
    assert connection.execute(select(Product.sale_price).where(Product.id == identifier)).scalar_one() == Decimal("260")
    changed = client.patch(f"/api/products/{identifier}/status", headers=editor, json={"is_active": False})
    assert changed.status_code == 200 and "cost" not in changed.json
    assert client.post("/api/products/calculate-price", headers=blind_writer, json={"cost": "200", "mode": "manual", "value": "150"}).status_code == 403


@pytest.mark.parametrize("field", ["cost", "sale_price"])
@pytest.mark.parametrize("allowed", [False, True])
def test_price_update_authorization_uses_existing_decorator(catalog, headers, token_factory, field, allowed):
    client, connection, _ = catalog
    product = save(catalog, headers)
    permissions = ["update:products"] + (["update:prices"] if allowed else [])
    editor = {"Authorization": "Bearer " + token_factory(permissions=permissions)}
    with patch("app.auth.decorators.check_permissions", wraps=check_permissions) as checks:
        response = client.put(f"/api/products/{product['id']}", headers=editor, json={field: "180"})
    assert response.status_code == (200 if allowed else 403)
    assert [call.args[0] for call in checks.call_args_list] == ["update:products", "update:prices"]
    stored = connection.execute(select(getattr(Product, field)).where(Product.id == product["id"])).scalar_one()
    assert stored == Decimal("180" if allowed else product[field])


def test_status_and_not_found(catalog, headers):
    client, _, _ = catalog
    product = save(catalog, headers)
    url = f"/api/products/{product['id']}/status"
    assert client.patch(url, headers=headers, json={"is_active": False}).json["is_active"] is False
    assert client.patch(url, headers=headers, json={"is_active": True}).json["is_active"] is True
    for body in [{"is_active": "false"}, {"is_active": True, "cost": 1}, {}]:
        assert client.patch(url, headers=headers, json=body).status_code == 400
    assert client.get("/api/products/9223372036854775808", headers=headers).status_code == 404
    assert client.put("/api/products/9223372036854775807", headers=headers, json={"name": "No existe"}).status_code == 404


def test_category_and_status_filters_exclude_unmatched_rows(catalog, headers):
    client, connection, category_id = catalog
    other_id = connection.execute(select(ProductCategory.id).where(ProductCategory.id != category_id)).scalars().first()
    expected = save(catalog, headers, is_active=False)
    save(catalog, headers, category_id=other_id, is_active=False)
    save(catalog, headers, is_active=True)
    result = client.get(f"/api/products?category_id={category_id}&is_active=false", headers=headers).json
    assert result["items"] == [expected]


def test_search_filters_and_stable_sql_pagination(catalog, headers):
    client, connection, category_id = catalog
    products = [save(catalog, headers, brand="Marca única", material="Titanio", name="Igual") for _ in range(5)]
    statements = []

    def capture(connection, cursor, statement, parameters, context, executemany):
        statements.append(statement)

    event.listen(connection, "before_cursor_execute", capture)
    try:
        result = client.get(f"/api/products?page=2&limit=2&search=tItAnIo&category_id={category_id}&is_active=true", headers=headers).json
    finally:
        event.remove(connection, "before_cursor_execute", capture)
    assert [row["id"] for row in result["items"]] == [row["id"] for row in products[2:4]]
    assert result["pagination"] == {"page": 2, "limit": 2, "total": 5, "total_pages": 3}
    selects = [statement for statement in statements if statement.lstrip().startswith("SELECT")]
    assert len(selects) == 2 and "LIMIT" in selects[1] and "OFFSET" in selects[1]
    assert client.get("/api/products?search=única", headers=headers).json["pagination"]["total"] == 5
    literal = save(catalog, headers, name="100%_real")
    assert client.get("/api/products?search=%25_", headers=headers).json["items"] == [literal]
    assert client.get("/api/products?search=inexistente", headers=headers).json["items"] == []
    assert client.get("/api/products?page=99", headers=headers).json["items"] == []


@pytest.mark.parametrize("query", ["page=0", "page=1.5", "limit=101", "limit=0", "category_id=-1", "is_active=yes", "sort_by=cost", "sort_order=random"])
def test_invalid_queries(catalog, headers, query):
    assert catalog[0].get("/api/products?" + query, headers=headers).status_code == 400


@pytest.mark.parametrize("sort_by", ["name", "sale_price", "updated_at"])
@pytest.mark.parametrize("sort_order", ["asc", "desc"])
def test_sorting(catalog, headers, sort_by, sort_order):
    client, _, _ = catalog
    products = [save(catalog, headers, name=name, sale_price=price) for name, price in [("Zeta", "100"), ("Ana", "300"), ("Luis", "200")]]
    expected = sorted(products, key=lambda row: Decimal(row[sort_by]) if sort_by == "sale_price" else row[sort_by], reverse=sort_order == "desc")
    assert client.get(f"/api/products?sort_by={sort_by}&sort_order={sort_order}", headers=headers).json["items"] == expected


def test_price_endpoint_is_read_only_and_allows_loss(catalog, headers):
    client, connection, _ = catalog
    policy_before = client.get("/api/commercial-policies", headers=headers).json
    response = client.post("/api/products/calculate-price", headers=headers, json={"cost": "200", "mode": "manual", "value": "150"})
    assert response.status_code == 200
    assert response.json == {"cost": "200.00", "suggested_price": "260.00", "sale_price": "150.00", "estimated_profit": "-50.00", "below_cost": True}
    assert connection.execute(select(Product.id)).all() == []
    assert client.get("/api/commercial-policies", headers=headers).json == policy_before
    assert save(catalog, headers, sale_price="150")["sale_price"] == "150.00"
    assert client.post("/api/products/calculate-price", headers=headers, json={"cost": "-1", "mode": "manual", "value": "150"}).status_code == 422


def test_policy_audit_and_changes_only_affect_future_suggestions(catalog, headers, claims):
    client, connection, _ = catalog
    product = save(catalog, headers)
    before = client.get("/api/commercial-policies", headers=headers).json
    assert {key: before[key] for key in POLICY} == POLICY
    assert before["id"] == 1 and before["updated_by_id"] is None
    response = client.put("/api/commercial-policies", headers=headers, json={**POLICY, "default_markup_percentage": "60"})
    assert response.status_code == 200, response.json
    assert response.json["updated_by_id"] == connection.execute(select(User.id).where(User.auth0_sub == claims["sub"])).scalar_one()
    assert response.json["updated_at"] >= before["updated_at"]
    assert client.post("/api/products/calculate-price", headers=headers, json={"cost": "200", "mode": "percentage"}).json["suggested_price"] == "320.00"
    assert client.get(f"/api/products/{product['id']}", headers=headers).json["sale_price"] == "260.00"
    assert connection.execute(select(CommercialPolicy.id)).scalars().all() == [1]
    assert client.post("/api/commercial-policies", headers=headers, json=POLICY).status_code == 405
    assert client.delete("/api/commercial-policies", headers=headers).status_code == 405


@pytest.mark.parametrize("field,value", [
    ("default_markup_percentage", "-1"), ("default_markup_percentage", "NaN"), ("default_markup_percentage", True),
    ("receptionist_sale_limit", "0"), ("receptionist_max_discount", "-1"),
    ("minimum_deposit_percentage", "0"), ("minimum_deposit_percentage", "100.001"),
    ("updated_by_id", 999), ("id", 2),
])
def test_invalid_policies_leave_values_unchanged(catalog, headers, field, value):
    client, _, _ = catalog
    response = client.put("/api/commercial-policies", headers=headers, json={**POLICY, field: value})
    assert response.status_code == 400
    assert field in response.json["error"]["fields"]
    actual = client.get("/api/commercial-policies", headers=headers).json
    assert {key: actual[key] for key in POLICY} == POLICY


def test_policy_permission_enforcement(catalog, token_factory):
    client, _, _ = catalog
    reader = {"Authorization": "Bearer " + token_factory(permissions=["read:policies"])}
    assert client.get("/api/commercial-policies", headers=reader).status_code == 200
    assert client.put("/api/commercial-policies", headers=reader, json=POLICY).status_code == 403
    assert client.get("/api/commercial-policies").status_code == 401
    assert client.get("/api/products").status_code == 401
