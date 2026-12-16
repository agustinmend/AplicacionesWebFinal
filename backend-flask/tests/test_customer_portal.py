from datetime import timedelta
from decimal import Decimal

import pytest
from sqlalchemy import delete, insert, select, update

from app.models.commercial_policy import CommercialPolicy
from app.models.customer import Customer
from app.models.inventory import Inventory
from app.models.inventory_movement import InventoryMovement
from app.models.order import Order, OrderItem
from app.models.payment import Payment
from app.models.prescription import Prescription
from app.models.product import Product
from app.models.promotion import Promotion
from app.models.user import User
from test_orders import NOW, orders
from test_support.auth import ROLES_CLAIM

OWN = ["read:own-orders", "create:own-orders", "read:own-prescriptions"]


@pytest.fixture
def portal(orders, claims, token_factory):
    client, connection, ids = orders
    connection.execute(update(Customer).where(Customer.id == ids["customer_id"]).values(user_id=ids["user"]))
    second_sub = claims["sub"] + "-second"
    second_user = connection.execute(insert(User).values(auth0_sub=second_sub, full_name="Segunda identidad", email="same@example.test").returning(User.id)).scalar_one()
    connection.execute(update(Customer).where(Customer.id == ids["other_customer"]).values(user_id=second_user))
    connection.execute(update(Promotion).where(Promotion.id == ids["promotion"]).values(description="Condiciones informativas"))
    first = {"Authorization": "Bearer " + token_factory(permissions=OWN, **{ROLES_CLAIM: ["CUSTOMER"]})}
    second = {"Authorization": "Bearer " + token_factory(sub=second_sub, permissions=OWN, **{ROLES_CLAIM: ["CUSTOMER"]})}
    reviewer = {"Authorization": "Bearer " + token_factory(permissions=["review:orders", "read:orders"])}
    return client, connection, ids, first, second, reviewer


def request_body(ids, product=0, **values):
    return {"branch_id": ids["branch_id"], "items": [{"product_id": ids["products"][product], "quantity": 2}], **values}


def submit(portal, **values):
    client, _, ids, first, _, _ = portal
    response = client.post("/api/me/orders", headers=first, json=request_body(ids, **values))
    assert response.status_code == 201, response.json
    return response.json


def test_public_catalog_normal_prices_current_promotions_and_private_fields(portal):
    client, connection, ids, *_ = portal
    connection.execute(update(Product).where(Product.id == ids["products"][4]).values(is_active=False))
    response = client.get("/api/catalog/products?limit=1&sort_by=sale_price&sort_order=desc")
    assert response.status_code == 200 and len(response.json["items"]) == 1
    assert response.json["pagination"]["total"] >= 4
    product = client.get(f"/api/catalog/products/{ids['products'][0]}?branch_id={ids['branch_id']}").json
    assert product["sale_price"] == "200.00" and product["availability"] == [{"branch_id": ids["branch_id"], "branch_name": product["availability"][0]["branch_name"], "available": True}]
    assert not {"cost", "minimum_stock", "reserved_quantity", "defective_quantity", "minimum_deposit_percentage"} & product.keys()
    assert client.get(f"/api/catalog/products/{ids['products'][4]}").status_code == 404
    assert client.get("/api/catalog/categories").status_code == client.get("/api/catalog/branches").status_code == 200
    promotions = client.get("/api/catalog/promotions?is_current=false").json["items"]
    promotion = next(item for item in promotions if item["id"] == ids["promotion"])
    assert promotion["description"] == "Condiciones informativas"
    assert set(promotion) == {"id", "name", "description", "starts_at", "ends_at"}
    connection.execute(update(Promotion).where(Promotion.id == ids["promotion"]).values(ends_at=NOW-timedelta(seconds=1), starts_at=NOW-timedelta(days=2)))
    assert ids["promotion"] not in [item["id"] for item in client.get("/api/catalog/promotions").json["items"]]


def test_public_filters_search_pagination_and_missing_inventory(portal):
    client, connection, ids, *_ = portal
    connection.execute(update(Product).where(Product.id == ids["products"][0]).values(brand="Marca única", material="Titanio", color="Azul", size="M"))
    params = {"search": "pedidos", "category_id": 0, "brand": "única", "material": "Titanio", "color": "Azul", "size": "M"}
    params["category_id"] = connection.execute(select(Product.category_id).where(Product.id == ids["products"][0])).scalar_one()
    response = client.get("/api/catalog/products", query_string=params)
    assert [item["id"] for item in response.json["items"]] == [ids["products"][0]]
    product = client.get(f"/api/catalog/products/{ids['products'][0]}?branch_id={ids['other_branch']}").json
    assert len(product["availability"]) == 1
    connection.execute(update(Inventory).where(Inventory.product_id == ids["products"][0], Inventory.branch_id == ids["other_branch"]).values(available_quantity=0, reserved_quantity=20))
    assert client.get(f"/api/catalog/products/{ids['products'][0]}?branch_id={ids['other_branch']}").json["availability"][0]["available"] is False
    assert client.get("/api/catalog/products?limit=101").status_code == 400
    assert client.get("/api/catalog/products?sort_by=cost").status_code == 400


def test_catalog_branch_filters_products_before_counting_and_paging(portal):
    client, connection, ids, *_ = portal
    connection.execute(update(Inventory).where(Inventory.product_id == ids["products"][0], Inventory.branch_id == ids["branch_id"]).values(available_quantity=0, reserved_quantity=20, defective_quantity=5))
    connection.execute(delete(Inventory).where(Inventory.product_id == ids["products"][4], Inventory.branch_id == ids["branch_id"]))
    params = {"search": "Producto pedidos", "branch_id": ids["branch_id"], "limit": 1}
    first = client.get("/api/catalog/products", query_string=params).json
    second = client.get("/api/catalog/products", query_string={**params, "page": 2}).json
    assert first["pagination"]["total"] == second["pagination"]["total"] == 3
    assert first["pagination"]["total_pages"] == 3
    assert [first["items"][0]["id"], second["items"][0]["id"]] == ids["products"][1:3]
    other = client.get("/api/catalog/products", query_string={**params, "branch_id": ids["other_branch"], "limit": 20}).json
    assert other["pagination"]["total"] == 5
    assert {item["id"] for item in other["items"]} == set(ids["products"])
    assert all(len(item["availability"]) == 1 for item in other["items"])


def test_online_request_identity_prices_and_absence_of_side_effects(portal):
    client, connection, ids, first, second, _ = portal
    order = submit(portal)
    assert order["status"] == "PENDING_REVIEW" and order["origin"] == "ONLINE" and order["order_type"] == "DIRECT"
    assert order["total"] == "400.00" and order["discount_amount"] == "0.00"
    assert not {"customer_id", "created_by_id", "manufacturing_cost", "discount_reason", "discount_applied_by_id"} & order.keys()
    assert "unit_cost" not in order["items"][0]
    row = connection.execute(select(Order).where(Order.id == order["id"])).mappings().one()
    assert row["customer_id"] == ids["customer_id"] and row["created_by_id"] == ids["user"]
    assert row["promotion_id"] is row["discount_reason"] is row["discount_applied_by_id"] is None
    assert connection.execute(select(InventoryMovement.id)).all() == connection.execute(select(Payment.id)).all() == []
    assert client.get("/api/me/orders", headers=second).json["items"] == []
    assert client.get(f"/api/me/orders/{order['id']}", headers=second).status_code == 404
    assert client.get("/api/me/orders", headers=first, query_string={"customer_id": ids["other_customer"]}).json["items"][0]["id"] == order["id"]
    assert client.get("/api/orders", headers=first).status_code == 403


@pytest.mark.parametrize("field,value", [("customer_id", 1), ("created_by_id", 1), ("origin", "IN_STORE"), ("status", "REGISTERED"),
    ("discount", {"mode": "NONE"}), ("promotion_id", 1), ("discount_amount", "1"), ("total", "1"), ("permissions", ["review:orders"])])
def test_client_cannot_supply_commercial_or_identity_fields(portal, field, value):
    client, connection, ids, first, *_ = portal
    response = client.post("/api/me/orders", headers=first, json=request_body(ids, **{field: value}))
    assert response.status_code == 400
    assert connection.execute(select(Order.id)).all() == []


@pytest.mark.parametrize("changes,status", [({"quantity": 0}, 422), ({"quantity": -1}, 422), ({"quantity": True}, 422),
    ({"quantity": 1.2}, 422), ({"unit_price": "1"}, 400), ({"unit_cost": "1"}, 400)])
def test_request_item_validation(portal, changes, status):
    client, connection, ids, first, *_ = portal
    response = client.post("/api/me/orders", headers=first, json=request_body(ids, items=[{"product_id": ids["products"][0], "quantity": 1, **changes}]))
    assert response.status_code == status, response.json
    assert connection.execute(select(Order.id)).all() == []


def test_two_identities_prescriptions_related_orders_and_same_not_found_response(portal):
    client, connection, ids, first, second, _ = portal
    assert client.get("/api/me/prescriptions", headers=second).json["items"] == []
    own = client.get(f"/api/me/prescriptions/{ids['prescription']}", headers=first)
    assert own.status_code == 200 and own.json["right_sphere"] == "-1.50"
    assert "registered_by_id" not in own.json and "customer_phone" not in own.json
    foreign = client.get(f"/api/me/prescriptions/{ids['prescription']}", headers=second)
    missing = client.get("/api/me/prescriptions/9223372036854775807", headers=second)
    assert foreign.status_code == missing.status_code == 404 and foreign.json == missing.json
    data = request_body(ids, product=1, items=[{"product_id": ids["products"][1], "quantity": 1, "prescription_id": ids["prescription"]}])
    assert client.post("/api/me/orders", headers=second, json=data).status_code == 404
    order = client.post("/api/me/orders", headers=first, json=data)
    assert order.status_code == 201 and order.json["order_type"] == "CUSTOM"
    assert client.get(f"/api/me/prescriptions/{ids['prescription']}", headers=first).json["order_ids"] == [order.json["id"]]
    assert order.json["items"][0]["prescription"]["id"] == ids["prescription"]
    assert client.patch(f"/api/me/prescriptions/{ids['prescription']}", headers=first, json={}).status_code == 405


@pytest.mark.parametrize("roles", [["CUSTOMER"], [], ["ADMIN"]])
def test_own_prescription_requires_only_its_permission_not_staff_permissions_or_roles(portal, token_factory, roles):
    client, _, ids, *_ = portal
    headers = {"Authorization": "Bearer " + token_factory(permissions=["read:own-prescriptions"], **{ROLES_CLAIM: roles})}
    assert client.get(f"/api/me/prescriptions/{ids['prescription']}", headers=headers).status_code == 200
    assert client.get(f"/api/prescriptions/{ids['prescription']}", headers=headers).status_code == 403
    assert client.get("/api/products", headers=headers).status_code == 403


def test_customer_role_does_not_replace_the_own_prescription_permission(portal, token_factory):
    client, _, ids, *_ = portal
    path = f"/api/me/prescriptions/{ids['prescription']}"
    headers = {"Authorization": "Bearer " + token_factory(permissions=[], **{ROLES_CLAIM: ["CUSTOMER"]})}
    assert client.get(path).status_code == 401
    assert client.get(path, headers=headers).status_code == 403


@pytest.mark.parametrize("permission,path", [("read:own-orders", "/api/me/orders"), ("read:own-prescriptions", "/api/me/prescriptions")])
def test_private_authentication_permissions_and_unlinked_user(portal, token_factory, permission, path):
    client, *_ = portal
    assert client.get(path).status_code == 401
    assert client.get(path, headers={"Authorization": "Bearer " + token_factory(permissions=["read:orders", "read:prescriptions"])}).status_code == 403
    assert client.get(path, headers={"Authorization": "Bearer " + token_factory(sub="auth0|not-associated", permissions=[permission])}).status_code == 403


def test_accept_revalidates_prices_policy_and_reserves_once(portal):
    client, connection, ids, first, _, reviewer = portal
    order = submit(portal)
    connection.execute(update(Product).where(Product.id == ids["products"][0]).values(sale_price=250, cost=70))
    connection.execute(update(CommercialPolicy).values(minimum_deposit_percentage=60))
    response = client.post(f"/api/orders/{order['id']}/accept", headers=reviewer, json={})
    assert response.status_code == 200, response.json
    assert response.json["status"] == "REGISTERED" and response.json["total"] == "500.00" and response.json["minimum_deposit_percentage"] == "60.00"
    assert response.json["created_by_id"] == ids["user"]
    assert connection.execute(select(InventoryMovement.movement_type)).scalars().all() == ["RESERVE"]
    assert connection.execute(select(OrderItem.unit_cost).where(OrderItem.order_id == order["id"])).scalar_one() == Decimal("70")
    assert client.post(f"/api/orders/{order['id']}/accept", headers=reviewer, json={}).status_code == 409
    assert client.post(f"/api/orders/{order['id']}/reject", headers=reviewer, json={}).status_code == 409
    assert client.get(f"/api/me/orders/{order['id']}", headers=first).json["status"] == "REGISTERED"


def test_accept_insufficient_stock_rolls_back_and_reject_has_no_movements(portal):
    client, connection, ids, first, _, reviewer = portal
    order = submit(portal)
    connection.execute(update(Inventory).where(Inventory.product_id == ids["products"][0], Inventory.branch_id == ids["branch_id"]).values(available_quantity=1))
    connection.execute(update(Product).where(Product.id == ids["products"][0]).values(sale_price=999))
    assert client.post(f"/api/orders/{order['id']}/accept", headers=reviewer, json={}).status_code == 409
    current = client.get(f"/api/me/orders/{order['id']}", headers=first).json
    assert current["status"] == "PENDING_REVIEW" and current["total"] == "400.00"
    rejected = client.post(f"/api/orders/{order['id']}/reject", headers=reviewer, json={})
    assert rejected.status_code == 200 and rejected.json["status"] == "REJECTED" and rejected.json["pending_amount"] == "0.00"
    assert client.post(f"/api/orders/{order['id']}/reject", headers=reviewer, json={}).status_code == 409
    assert client.post(f"/api/orders/{order['id']}/accept", headers=reviewer, json={}).status_code == 409
    assert connection.execute(select(InventoryMovement.id)).all() == connection.execute(select(Payment.id)).all() == []
    assert connection.execute(select(OrderItem).where(OrderItem.order_id == order["id"])).first() is not None


def test_review_does_not_grant_discount_authority(portal, token_factory):
    client, connection, ids, first, _, reviewer = portal
    order = submit(portal)
    path = f"/api/orders/{order['id']}/accept"
    body = {"discount": {"mode": "NEGOTIATED", "amount": "20", "reason": "Acuerdo presencial"}}
    assert client.post(path, headers=first, json={}).status_code == 403
    assert client.post(path, headers=reviewer, json=body).status_code == 403
    authorized = {"Authorization": "Bearer " + token_factory(permissions=["review:orders", "apply:discounts"])}
    response = client.post(path, headers=authorized, json=body)
    assert response.status_code == 200 and response.json["discount_amount"] == "20.00" and response.json["total"] == "380.00"
    assert response.json["discount_applied_by_id"] == ids["user"]


def test_review_quote_has_its_own_decorator_and_no_writes(portal):
    client, connection, ids, first, _, reviewer = portal
    order = submit(portal)
    body = {**request_body(ids), "customer_id": ids["customer_id"], "discount": {"mode": "NONE"}}
    path = f"/api/orders/{order['id']}/review-quote"
    assert client.post(path, headers=first, json=body).status_code == 403
    assert client.post(path, headers=reviewer, json=body).status_code == 200
    assert connection.execute(select(InventoryMovement.id)).all() == []
    assert connection.execute(select(Order.status).where(Order.id == order["id"])).scalar_one() == "PENDING_REVIEW"


def test_review_quote_can_recover_after_reducing_quantity_without_removing_product(portal):
    client, connection, ids, _, _, reviewer = portal
    order = submit(portal)
    body = {**request_body(ids), "customer_id": ids["customer_id"], "discount": {"mode": "NONE"}}
    path = f"/api/orders/{order['id']}/review-quote"
    body["items"][0]["quantity"] = 1000
    assert client.post(path, headers=reviewer, json=body).status_code == 409
    body["items"][0]["quantity"] = 1
    response = client.post(path, headers=reviewer, json=body)
    assert response.status_code == 200 and response.json["items"][0]["quantity"] == 1
    assert connection.execute(select(InventoryMovement.id)).all() == []
    assert connection.execute(select(Order.status).where(Order.id == order["id"])).scalar_one() == "PENDING_REVIEW"


def test_own_order_filters_are_paginated_on_server(portal):
    client, _, ids, first, second, _ = portal
    submit(portal)
    submit(portal)
    assert client.post("/api/me/orders", headers=second, json=request_body(ids)).status_code == 201
    response = client.get("/api/me/orders?status=PENDING_REVIEW&page=2&limit=1&sort_by=id&sort_order=asc", headers=first)
    assert response.status_code == 200 and response.json["pagination"]["total"] == 2 and len(response.json["items"]) == 1
    assert client.get("/api/me/orders?status=DELIVERED", headers=first).json["items"] == []


@pytest.mark.parametrize("case,expected", [("inactive", 422), ("missing_product", 404), ("missing_branch", 404), ("missing_prescription", 422), ("empty", 400)])
def test_request_rejects_invalid_references_without_saving(portal, case, expected):
    client, connection, ids, first, *_ = portal
    data = request_body(ids)
    if case == "inactive":
        connection.execute(update(Product).where(Product.id == ids["products"][0]).values(is_active=False))
    elif case == "missing_product":
        data["items"][0]["product_id"] = 9223372036854775807
    elif case == "missing_branch":
        data["branch_id"] = 9223372036854775807
    elif case == "missing_prescription":
        data = request_body(ids, product=1)
    else:
        data["items"] = []
    response = client.post("/api/me/orders", headers=first, json=data)
    assert response.status_code == expected, response.json
    assert connection.execute(select(Order.id)).all() == []


def test_accept_revalidates_prescription_membership_and_product_status(portal):
    client, connection, ids, first, _, reviewer = portal
    order = submit(portal, items=[{"product_id": ids["products"][1], "quantity": 1, "prescription_id": ids["prescription"]}])
    connection.execute(update(Prescription).where(Prescription.id == ids["prescription"]).values(customer_id=ids["other_customer"]))
    assert client.post(f"/api/orders/{order['id']}/accept", headers=reviewer, json={}).status_code == 422
    assert connection.execute(select(Order.status).where(Order.id == order["id"])).scalar_one() == "PENDING_REVIEW"
    connection.execute(update(Prescription).where(Prescription.id == ids["prescription"]).values(customer_id=ids["customer_id"]))
    connection.execute(update(Product).where(Product.id == ids["products"][1]).values(is_active=False))
    assert client.post(f"/api/orders/{order['id']}/accept", headers=reviewer, json={}).status_code == 422
    assert connection.execute(select(InventoryMovement.id)).all() == []


def test_reviewer_applies_promotion_and_must_respect_negotiated_policy(portal, token_factory):
    client, _, ids, _, _, _ = portal
    authorized = {"Authorization": "Bearer " + token_factory(permissions=["review:orders", "apply:discounts"])}
    order = submit(portal)
    path = f"/api/orders/{order['id']}/accept"
    refused = client.post(path, headers=authorized, json={"discount": {"mode": "NEGOTIATED", "amount": "21", "reason": "Acuerdo"}})
    assert refused.status_code == 403
    accepted = client.post(path, headers=authorized, json={"discount": {"mode": "PROMOTION", "promotion_id": ids["promotion"]}})
    assert accepted.status_code == 200 and accepted.json["total"] == "360.00" and accepted.json["discount_amount"] == "40.00"


def test_promotion_description_is_validated_and_persisted(portal, token_factory):
    client, _, ids, *_ = portal
    headers = {"Authorization": "Bearer " + token_factory(permissions=["update:promotions"])}
    path = f"/api/promotions/{ids['promotion']}"
    assert client.put(path, headers=headers, json={"description": {"invalid": True}}).status_code == 400
    response = client.put(path, headers=headers, json={"description": "  Condiciones actualizadas  "})
    assert response.status_code == 200 and response.json["description"] == "Condiciones actualizadas"
    assert client.get("/api/catalog/promotions").json["items"][0]["description"] == "Condiciones actualizadas"
