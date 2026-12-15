from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import patch

import pytest
from sqlalchemy import delete, event, insert, select, update
from sqlalchemy.orm import scoped_session, sessionmaker

from app.extensions import db
from app.models.branch import Branch
from app.models.commercial_policy import CommercialPolicy
from app.models.customer import Customer
from app.models.inventory import Inventory
from app.models.inventory_movement import InventoryMovement
from app.models.order import Order, OrderItem, ORDER_STATUSES
from app.models.payment import Payment
from app.models.prescription import Prescription
from app.models.product import Product
from app.models.product_category import ProductCategory
from app.models.promotion import Promotion
from app.models.user import User
from app.repositories import inventory_movements as movements
from test_support.auth import AUDIENCE, DOMAIN, ROLES_CLAIM

PERMISSIONS = ["read:orders", "create:orders", "update:orders", "apply:discounts"]
NOW = datetime(2026, 12, 20, 12, tzinfo=timezone.utc)


@pytest.fixture
def orders(app, auth_jwks, claims):
    app.config.update(AUTH0_DOMAIN=DOMAIN, AUTH0_AUDIENCE=AUDIENCE, AUTH0_ROLES_CLAIM=ROLES_CLAIM)
    with app.app_context():
        connection = db.engine.connect()
    transaction = connection.begin()
    connection.execute(delete(Payment))
    connection.execute(delete(InventoryMovement))
    connection.execute(delete(OrderItem))
    connection.execute(delete(Order))
    customer = connection.execute(insert(Customer).values(full_name="Ana cliente pedidos", phone="70012345").returning(Customer.id)).scalar_one()
    other = connection.execute(insert(Customer).values(full_name="Otro cliente pedidos", phone="70099999").returning(Customer.id)).scalar_one()
    branch = connection.execute(select(Branch.id)).scalars().first()
    other_branch = connection.execute(insert(Branch).values(name="Sucursal pedidos de prueba", address="Prueba").returning(Branch.id)).scalar_one()
    user = connection.execute(select(User.id).where(User.auth0_sub == claims["sub"])).scalars().first()
    if user is None:
        user = connection.execute(insert(User).values(auth0_sub=claims["sub"], full_name="Responsable pedidos").returning(User.id)).scalar_one()
    category = connection.execute(select(ProductCategory.id)).scalars().first()
    products = []
    for index, (tracked, prescription, manufacturing) in enumerate([(True, False, False), (False, True, True), (False, True, False), (False, False, True), (True, False, False)]):
        product = connection.execute(insert(Product).values(category_id=category, name=f"Producto pedidos {index}", tracks_stock=tracked, requires_prescription=prescription, requires_manufacturing=manufacturing, cost=Decimal("50"), sale_price=Decimal("200"), is_active=True).returning(Product.id)).scalar_one()
        products.append(product)
        if tracked:
            for branch_id in [branch, other_branch]:
                connection.execute(insert(Inventory).values(product_id=product, branch_id=branch_id, available_quantity=20, reserved_quantity=0, defective_quantity=0, minimum_stock=0))
    prescription = connection.execute(insert(Prescription).values(customer_id=customer, branch_id=branch, registered_by_id=user, origin="INTERNAL", prescribed_at=NOW.date(), right_sphere=Decimal("-1.50")).returning(Prescription.id)).scalar_one()
    promotion = connection.execute(insert(Promotion).values(name="Promoción pedidos", discount_type="PERCENTAGE", discount_value=Decimal("10"), starts_at=NOW-timedelta(days=1), ends_at=NOW+timedelta(days=1), is_active=True, created_by_id=user).returning(Promotion.id)).scalar_one()
    connection.execute(update(CommercialPolicy).values(receptionist_sale_limit=Decimal("1000"), receptionist_max_discount=Decimal("20"), minimum_deposit_percentage=Decimal("50")))
    original = db.session
    db.session = scoped_session(sessionmaker(bind=connection, join_transaction_mode="create_savepoint"))
    try:
        with patch("app.services.promotion_rules.current_time", return_value=NOW):
            yield app.test_client(), connection, {"customer_id": customer, "branch_id": branch, "other_customer": other, "other_branch": other_branch, "user": user, "products": products, "prescription": prescription, "promotion": promotion}
    finally:
        db.session.remove()
        db.session = original
        transaction.rollback()
        connection.close()


@pytest.fixture
def headers(token_factory):
    return {"Authorization": "Bearer " + token_factory(permissions=PERMISSIONS)}


def body(ids, **values):
    return {"customer_id": ids["customer_id"], "branch_id": ids["branch_id"], "items": [{"product_id": ids["products"][0], "quantity": 2}], "discount": {"mode": "NONE"}, **values}


def create(orders, headers, **values):
    response = orders[0].post("/api/orders", headers=headers, json=body(orders[2], **values))
    assert response.status_code == 201, response.json
    return response.json


def edit_data(order):
    return {"customer_id": order["customer_id"], "branch_id": order["branch_id"], "items": [{key: item[key] for key in ["id", "product_id", "quantity", "prescription_id"]} for item in order["items"] if item["quantity"] > 0], "estimated_delivery_date": order["estimated_delivery_date"], "discount": {"mode": "NONE"}}


def test_register_reserves_historical_prices_costs_and_identity(orders, headers, token_factory):
    client, connection, ids = orders
    created = create(orders, headers)
    assert created["order_type"] == "DIRECT" and created["status"] == "REGISTERED" and created["origin"] == "IN_STORE"
    assert created["created_by_id"] == ids["user"] and created["subtotal"] == created["total"] == "400.00"
    assert created["minimum_deposit"] == "200.00" and created["minimum_deposit_percentage"] == "50.00"
    assert "manufacturing_cost" not in created and "unit_cost" not in created["items"][0]
    stock = connection.execute(select(Inventory).where(Inventory.product_id == ids["products"][0], Inventory.branch_id == ids["branch_id"])).mappings().one()
    assert stock["available_quantity"] == 18 and stock["reserved_quantity"] == 2
    movement = connection.execute(select(InventoryMovement)).mappings().one()
    assert movement["order_item_id"] == created["items"][0]["id"] and movement["unit_cost"] == Decimal("50") and not movement["from_reserved"]
    connection.execute(update(Product).where(Product.id == ids["products"][0]).values(sale_price=999, cost=800))
    connection.execute(update(CommercialPolicy).values(minimum_deposit_percentage=80))
    costs = {"Authorization": "Bearer " + token_factory(permissions=[*PERMISSIONS, "read:costs"])}
    historical = client.get(f"/api/orders/{created['id']}", headers=costs).json
    assert historical["items"][0]["unit_price"] == "200.00" and historical["items"][0]["unit_cost"] == "50.00"
    assert historical["manufacturing_cost"] == "0.00" and historical["minimum_deposit_percentage"] == "50.00"


@pytest.mark.parametrize("product_index,expected", [(1, "CUSTOM"), (2, "DIRECT"), (3, "CUSTOM")])
def test_manufacturing_and_prescription_are_independent_and_no_stock_movements_for_services(orders, headers, product_index, expected):
    ids = orders[2]
    created = create(orders, headers, items=[{"product_id": ids["products"][product_index], "quantity": 1, "prescription_id": ids["prescription"]}])
    assert created["order_type"] == expected
    assert created["minimum_deposit"] == "100.00"
    assert orders[1].execute(select(InventoryMovement.id)).all() == []


@pytest.mark.parametrize("field,value", [("items", []), ("items", {}), ("customer_id", 9223372036854775807), ("branch_id", 9223372036854775807), ("status", "CONFIRMED"), ("origin", "ONLINE"), ("total", "1"), ("manufacturing_cost", "0"), ("minimum_deposit_percentage", "1"), ("created_by_id", 1), ("permissions", ["apply:special-discounts"]), ("estimated_delivery_date", "2026-02-30")])
def test_invalid_order_fields(orders, headers, field, value):
    response = orders[0].post("/api/orders", headers=headers, json=body(orders[2], **{field: value}))
    assert response.status_code in (400, 404, 422), response.json
    assert orders[1].execute(select(Order.id)).all() == []
    assert orders[1].execute(select(InventoryMovement.id)).all() == []


@pytest.mark.parametrize("values,status", [({"quantity": 0}, 422), ({"quantity": -1}, 422), ({"quantity": 1.5}, 422), ({"quantity": True}, 422), ({"quantity": 21}, 409), ({"product_id": 9223372036854775807}, 404), ({"unit_price": "0"}, 400), ({"unit_cost": "0"}, 400)])
def test_invalid_items(orders, headers, values, status):
    ids = orders[2]
    response = orders[0].post("/api/orders", headers=headers, json=body(ids, items=[{"product_id": ids["products"][0], "quantity": 1, **values}]))
    assert response.status_code == status, response.json
    assert orders[1].execute(select(Order.id)).all() == []


def test_inactive_and_aggregate_product_quantities(orders, headers):
    client, connection, ids = orders
    response = client.post("/api/orders", headers=headers, json=body(ids, items=[{"product_id": ids["products"][0], "quantity": 11}] * 2))
    assert response.status_code == 409
    connection.execute(update(Product).where(Product.id == ids["products"][0]).values(is_active=False))
    assert client.post("/api/orders", headers=headers, json=body(ids)).status_code == 422


@pytest.mark.parametrize("subtotal,amount,status", [("800", "20", 201), ("800", "21", 403), ("999.99", "20", 201), ("1000", "20", 403), ("10", "11", 422), ("800", "0", 400), ("800", "-1", 400)])
def test_rn03_configured_limits(orders, headers, subtotal, amount, status):
    client, connection, ids = orders
    connection.execute(update(Product).where(Product.id == ids["products"][0]).values(sale_price=Decimal(subtotal)))
    response = client.post("/api/orders", headers=headers, json=body(ids, items=[{"product_id": ids["products"][0], "quantity": 1}], discount={"mode": "NEGOTIATED", "amount": amount, "reason": "Acuerdo cliente"}))
    assert response.status_code == status, response.json


def test_special_discounts_and_changed_policies(orders, headers, token_factory):
    client, connection, ids = orders
    connection.execute(update(CommercialPolicy).values(receptionist_sale_limit=Decimal("300"), receptionist_max_discount=Decimal("10")))
    assert client.post("/api/orders", headers=headers, json=body(ids, discount={"mode": "NEGOTIATED", "amount": "20", "reason": "Acuerdo"})).status_code == 403
    special = {"Authorization": "Bearer " + token_factory(permissions=["create:orders", "apply:special-discounts"])}
    created = create(orders, special, discount={"mode": "NEGOTIATED", "amount": "100", "reason": " Acuerdo extraordinario "})
    assert created["discount_reason"] == "Acuerdo extraordinario" and created["total"] == "300.00" and created["discount_applied_by_id"] == ids["user"]
    assert client.post("/api/orders", headers=special, json=body(ids, discount={"mode": "PROMOTION", "promotion_id": ids["promotion"]})).status_code == 403


def test_promotion_history_and_no_accumulation(orders, headers):
    client, connection, ids = orders
    created = create(orders, headers, discount={"mode": "PROMOTION", "promotion_id": ids["promotion"]})
    assert created["discount_amount"] == "40.00" and created["total"] == "360.00"
    connection.execute(update(Promotion).where(Promotion.id == ids["promotion"]).values(discount_value=90))
    assert client.get(f"/api/orders/{created['id']}", headers=headers).json["discount_amount"] == "40.00"
    for discount in [{"mode": "PROMOTION", "promotion_id": ids["promotion"], "amount": "20"}, {"mode": "NEGOTIATED", "amount": "20", "reason": "Acuerdo", "promotion_id": ids["promotion"]}, {"mode": "NONE", "amount": "20"}, {"mode": "OTHER"}, {"mode": []}]:
        assert client.post("/api/orders", headers=headers, json=body(ids, discount=discount)).status_code == 400


@pytest.mark.parametrize("change", [{"ends_at": NOW}, {"is_active": False}, {"starts_at": NOW + timedelta(hours=1)}])
def test_promotion_must_be_current(orders, headers, change):
    client, connection, ids = orders
    connection.execute(update(Promotion).where(Promotion.id == ids["promotion"]).values(**change))
    assert client.post("/api/orders", headers=headers, json=body(ids, discount={"mode": "PROMOTION", "promotion_id": ids["promotion"]})).status_code == 422


def test_prescriptions_membership_and_limited_selector(orders, headers, token_factory):
    client, connection, ids = orders
    row = {"product_id": ids["products"][1], "quantity": 1}
    assert client.post("/api/orders", headers=headers, json=body(ids, items=[row])).status_code == 422
    assert client.post("/api/orders", headers=headers, json=body(ids, items=[{**row, "prescription_id": 9223372036854775807}])).status_code == 404
    assert client.post("/api/orders", headers=headers, json=body(ids, customer_id=ids["other_customer"], items=[{**row, "prescription_id": ids["prescription"]}])).status_code == 422
    response = client.get(f"/api/orders/customer-prescriptions?customer_id={ids['customer_id']}&limit=1", headers=headers)
    assert response.status_code == 200 and set(response.json["items"][0]) == {"id", "origin", "prescribed_at"}
    assert client.get("/api/prescriptions", headers=headers).status_code == 403
    assert client.get(f"/api/prescriptions/{ids['prescription']}", headers=headers).status_code == 403


def test_quote_no_persistence_and_edit_uses_historical_prices(orders, headers):
    client, connection, ids = orders
    quote = client.post("/api/orders/quote", headers=headers, json=body(ids))
    assert quote.status_code == 200 and quote.json["total"] == "400.00", quote.json
    assert connection.execute(select(Order.id)).all() == [] and connection.execute(select(InventoryMovement.id)).all() == []
    created = create(orders, headers)
    connection.execute(update(Product).where(Product.id == ids["products"][0]).values(sale_price=900, cost=800))
    response = client.post("/api/orders/quote", headers=headers, json={**edit_data(created), "order_id": created["id"]})
    assert response.status_code == 200 and response.json["total"] == "400.00", response.json
    assert len(connection.execute(select(InventoryMovement.id)).all()) == 1


def test_update_delta_release_remove_and_idempotent_reservations(orders, headers):
    client, connection, ids = orders
    created = create(orders, headers)
    data = edit_data(created)
    data["items"][0]["quantity"] = 4
    updated = client.put(f"/api/orders/{created['id']}", headers=headers, json=data)
    assert updated.status_code == 200 and updated.json["total"] == "800.00", updated.json
    assert client.put(f"/api/orders/{created['id']}", headers=headers, json=data).status_code == 200
    assert len(connection.execute(select(InventoryMovement.id)).all()) == 2
    data["items"][0]["quantity"] = 1
    assert client.put(f"/api/orders/{created['id']}", headers=headers, json=data).status_code == 200
    data["items"] = [{"product_id": ids["products"][3], "quantity": 1}]
    response = client.put(f"/api/orders/{created['id']}", headers=headers, json=data)
    assert response.status_code == 200 and response.json["order_type"] == "CUSTOM", response.json
    assert response.json["items"][0]["quantity"] == 0
    stock = connection.execute(select(Inventory).where(Inventory.product_id == ids["products"][0], Inventory.branch_id == ids["branch_id"])).mappings().one()
    assert stock["available_quantity"] == 20 and stock["reserved_quantity"] == 0
    assert [row[0] for row in connection.execute(select(InventoryMovement.quantity).order_by(InventoryMovement.id))] == [2, 2, 3, 1]


def test_update_rollback_and_branch_transfer(orders, headers):
    client, connection, ids = orders
    created = create(orders, headers)
    data = edit_data(created)
    data["items"][0]["quantity"] = 21
    response = client.put(f"/api/orders/{created['id']}", headers=headers, json=data)
    assert response.status_code == 409
    assert client.get(f"/api/orders/{created['id']}", headers=headers).json == created
    data = edit_data(created)
    data["branch_id"] = ids["other_branch"]
    assert client.put(f"/api/orders/{created['id']}", headers=headers, json=data).status_code == 200
    stocks = connection.execute(select(Inventory.branch_id, Inventory.available_quantity, Inventory.reserved_quantity).where(Inventory.product_id == ids["products"][0])).all()
    assert (ids["branch_id"], 20, 0) in stocks and (ids["other_branch"], 18, 2) in stocks


@pytest.mark.parametrize("status", [value for value in ORDER_STATUSES if value not in ("REGISTERED", "CONFIRMED")])
def test_edit_rejects_non_editable_states(orders, headers, status):
    created = create(orders, headers)
    orders[1].execute(update(Order).where(Order.id == created["id"]).values(status=status))
    assert orders[0].put(f"/api/orders/{created['id']}", headers=headers, json=edit_data(created)).status_code == 409


def test_confirmed_edit_historical_prices_new_prices_and_discount_revalidation(orders, headers):
    client, connection, ids = orders
    created = create(orders, headers, discount={"mode": "NEGOTIATED", "amount": "20", "reason": "Acuerdo"})
    connection.execute(update(Order).where(Order.id == created["id"]).values(status="CONFIRMED"))
    connection.execute(update(Product).where(Product.id.in_(ids["products"])).values(sale_price=900, cost=700))
    connection.execute(update(CommercialPolicy).values(receptionist_max_discount=10, minimum_deposit_percentage=90))
    data = edit_data(created)
    data["discount"] = {"mode": "NEGOTIATED", "amount": "20", "reason": "Acuerdo"}
    assert client.put(f"/api/orders/{created['id']}", headers=headers, json=data).status_code == 403
    data["discount"] = {"mode": "NONE"}
    data["items"].append({"product_id": ids["products"][3], "quantity": 1})
    response = client.put(f"/api/orders/{created['id']}", headers=headers, json=data)
    assert response.status_code == 200, response.json
    assert response.json["status"] == "REGISTERED" and response.json["minimum_deposit_percentage"] == "50.00"
    assert [item["unit_price"] for item in response.json["items"]] == ["200.00", "900.00"]


def test_failure_after_inventory_write_rolls_back_everything(orders, headers):
    original = movements.add_movement
    def fail(*args, **kwargs):
        original(*args, **kwargs)
        db.session.flush()
        raise RuntimeError("Fallo controlado de prueba")
    with patch.object(movements, "add_movement", side_effect=fail):
        assert orders[0].post("/api/orders", headers=headers, json=body(orders[2])).status_code == 500
    assert orders[1].execute(select(Order.id)).all() == [] and orders[1].execute(select(InventoryMovement.id)).all() == []


def test_queries_and_permissions(orders, headers, token_factory):
    client, connection, ids = orders
    created = create(orders, headers)
    response = client.get(f"/api/orders?search=00123&customer_id={ids['customer_id']}&branch_id={ids['branch_id']}&status=REGISTERED&order_type=DIRECT&origin=IN_STORE&limit=1", headers=headers)
    assert response.status_code == 200 and response.json["pagination"]["total"] == 1
    assert response.json["items"][0]["total"] == "400.00"
    assert client.get(f"/api/orders?search={created['id']}", headers=headers).json["pagination"]["total"] == 1
    assert client.get("/api/orders?search=sincoincidencias", headers=headers).json["items"] == []
    assert client.get("/api/orders/9223372036854775807", headers=headers).status_code == 404
    for query in ["page=0", "limit=101", "sort_by=total", "sort_order=other", "status=other", "origin=other", "starts_at=2026-12-15", "starts_at=2026-12-20T00:00:00Z&ends_at=2026-12-19T00:00:00Z"]:
        assert client.get("/api/orders?" + query, headers=headers).status_code == 400
    for method, path in [("get", "/api/orders"), ("get", f"/api/orders/{created['id']}"), ("post", "/api/orders"), ("put", f"/api/orders/{created['id']}"), ("post", "/api/orders/quote"), ("get", f"/api/orders/customer-prescriptions?customer_id={ids['customer_id']}")]:
        assert getattr(client, method)(path).status_code == 401
        customer = {"Authorization": "Bearer " + token_factory(permissions=[], **{ROLES_CLAIM: ["CUSTOMER"]})}
        assert getattr(client, method)(path, headers=customer, json=body(ids)).status_code == 403
    no_discount = {"Authorization": "Bearer " + token_factory(permissions=["create:orders"])}
    assert client.post("/api/orders", headers=no_discount, json=body(ids)).status_code == 201
    assert client.post("/api/orders", headers=no_discount, json=body(ids, discount={"mode": "NEGOTIATED", "amount": "1", "reason": "Acuerdo"})).status_code == 403


def test_promotion_is_not_subject_to_negotiated_limits_and_caps_total(orders, headers):
    client, connection, ids = orders
    connection.execute(update(Product).where(Product.id == ids["products"][0]).values(sale_price=1000))
    created = create(orders, headers, discount={"mode": "PROMOTION", "promotion_id": ids["promotion"]})
    assert created["discount_amount"] == "200.00"
    connection.execute(update(Promotion).where(Promotion.id == ids["promotion"]).values(discount_type="FIXED", discount_value=9999))
    created = create(orders, headers, discount={"mode": "PROMOTION", "promotion_id": ids["promotion"]})
    assert created["total"] == "0.00" and created["discount_amount"] == "2000.00"


def test_update_rejects_arbitrary_fields_and_preserves_previous_order(orders, headers):
    client, connection, ids = orders
    created = create(orders, headers)
    data = edit_data(created)
    for field in ["id", "created_by_id", "created_at", "status", "manufacturing_cost", "delivered_at", "minimum_deposit_percentage"]:
        assert client.put(f"/api/orders/{created['id']}", headers=headers, json={**data, field: 1}).status_code == 400
    invalid = [{**data, "items": []}, {**data, "items": [data["items"][0]] * 2}, {**data, "items": [{**data["items"][0], "id": 9223372036854775807}]}, {**data, "items": [{**data["items"][0], "product_id": ids["products"][4]}]}]
    for body_data in invalid:
        assert client.put(f"/api/orders/{created['id']}", headers=headers, json=body_data).status_code == 400
    del data["discount"]
    assert client.put(f"/api/orders/{created['id']}", headers=headers, json=data).status_code == 400
    assert client.get(f"/api/orders/{created['id']}", headers=headers).json == created


def test_update_revalidates_prescriptions_and_expired_promotions(orders, headers):
    client, connection, ids = orders
    created = create(orders, headers, items=[{"product_id": ids["products"][1], "quantity": 1, "prescription_id": ids["prescription"]}], discount={"mode": "PROMOTION", "promotion_id": ids["promotion"]})
    data = edit_data(created)
    data["customer_id"] = ids["other_customer"]
    assert client.put(f"/api/orders/{created['id']}", headers=headers, json=data).status_code == 422
    data = edit_data(created)
    data["discount"] = {"mode": "PROMOTION", "promotion_id": ids["promotion"]}
    connection.execute(update(Promotion).where(Promotion.id == ids["promotion"]).values(is_active=False))
    assert client.put(f"/api/orders/{created['id']}", headers=headers, json=data).status_code == 422
    assert client.get(f"/api/orders/{created['id']}", headers=headers).json == created


def test_list_has_fixed_query_count_and_sql_pagination(orders, headers):
    client, connection, ids = orders
    for _ in range(3):
        create(orders, headers)
    statements = []
    def capture(connection, cursor, statement, parameters, context, executemany):
        statements.append(statement)
    event.listen(connection, "before_cursor_execute", capture)
    try:
        response = client.get("/api/orders?page=2&limit=2&sort_by=id&sort_order=asc", headers=headers)
    finally:
        event.remove(connection, "before_cursor_execute", capture)
    assert response.status_code == 200 and len(response.json["items"]) == 1
    assert response.json["pagination"] == {"page": 2, "limit": 2, "total": 3, "total_pages": 2}
    selects = [sql for sql in statements if sql.lstrip().startswith("SELECT")]
    assert len(selects) == 4 and "LIMIT" in selects[1] and "OFFSET" in selects[1]


def test_edit_quote_and_selector_with_update_only_permission(orders, headers, token_factory):
    client, connection, ids = orders
    created = create(orders, headers)
    editor = {"Authorization": "Bearer " + token_factory(permissions=["update:orders"], **{ROLES_CLAIM: ["ADMIN", "RECEPTIONIST"]})}
    assert client.post("/api/orders/quote", headers=editor, json={**edit_data(created), "order_id": created["id"]}).status_code == 200
    assert client.post("/api/orders/quote", headers=editor, json=body(ids)).status_code == 403
    assert client.get(f"/api/orders/customer-prescriptions?customer_id={ids['customer_id']}", headers=editor).status_code == 200


def test_decimal_half_up_deposit_and_multiple_prescriptions(orders, headers):
    client, connection, ids = orders
    connection.execute(update(Product).where(Product.id == ids["products"][1]).values(sale_price=Decimal("0.01")))
    data = [{"product_id": ids["products"][1], "quantity": 1, "prescription_id": ids["prescription"]}]
    created = create(orders, headers, items=data)
    assert created["minimum_deposit"] == "0.01"
    assert client.post("/api/orders", headers=headers, json=body(ids, items=[*data, {"product_id": ids["products"][2], "quantity": 1}])).status_code == 422


def test_quote_rechecks_stock_when_saved_and_preserves_customer_privacy(orders, headers):
    client, connection, ids = orders
    assert client.post("/api/orders/quote", headers=headers, json=body(ids)).status_code == 200
    connection.execute(update(Inventory).where(Inventory.product_id == ids["products"][0], Inventory.branch_id == ids["branch_id"]).values(available_quantity=1))
    assert client.post("/api/orders", headers=headers, json=body(ids)).status_code == 409
    assert connection.execute(select(Order.id)).all() == []
    limited = client.get(f"/api/orders/customer-prescriptions?customer_id={ids['other_customer']}", headers=headers)
    assert limited.status_code == 200 and limited.json["items"] == []
