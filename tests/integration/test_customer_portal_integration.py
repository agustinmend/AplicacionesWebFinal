from unittest.mock import patch

import pytest
from django.test import Client, override_settings

from app.services import inventory
from app.services.errors import BusinessRuleError
from core.models import Customer, Inventory, InventoryMovement, Order, OrderItem, Payment, User
from test_orders_concurrency import commercial, run_together
from test_support.auth import AUDIENCE, DOMAIN, ROLES_CLAIM

pytestmark = pytest.mark.django_db(transaction=True)

OWN = ["read:own-orders", "create:own-orders", "read:own-prescriptions"]


@pytest.fixture
def portal(commercial, claims, token_factory):
    app, _, data, products = commercial
    first = User.objects.get(auth0_sub=claims["sub"])
    second = User.objects.create(auth0_sub=claims["sub"] + "-customer-b", full_name="Cliente B")
    customer_b = Customer.objects.create(full_name="Cliente comercial B", phone="70000001")
    for customer_id, user in ((data["customer_id"], first), (customer_b.pk, second)):
        result = app.test_cli_runner().invoke(args=["associate-demo-customer", "--customer-id", str(customer_id), "--auth0-sub", user.auth0_sub])
        assert result.exit_code == 0, result.output
    headers_a = {"Authorization": "Bearer " + token_factory(permissions=OWN, **{ROLES_CLAIM: ["CUSTOMER"]})}
    headers_b = {"Authorization": "Bearer " + token_factory(sub=second.auth0_sub, permissions=OWN, **{ROLES_CLAIM: ["CUSTOMER"]})}
    staff = {"Authorization": "Bearer " + token_factory(permissions=["review:orders", "read:orders", "create:payments", "deliver:orders", "create:prescriptions"])}
    body = {"branch_id": data["branch_id"], "items": [{"product_id": products[0].pk, "quantity": 2}]}
    return app, body, products, headers_a, headers_b, staff, data["customer_id"], customer_b.pk


@override_settings(AUTH0_DOMAIN=DOMAIN, AUTH0_AUDIENCE=AUDIENCE, AUTH0_ROLES_CLAIM=ROLES_CLAIM)
def test_two_subjects_same_database_and_private_resources(portal):
    app, body, products, first, second, staff, customer_a, customer_b = portal
    client = app.test_client()
    flask_profile = client.get("/api/auth/me", headers=first)
    django_profile = Client().get("/api/auth/me", HTTP_AUTHORIZATION=first["Authorization"])
    assert flask_profile.status_code == django_profile.status_code == 200
    assert flask_profile.json["id"] == django_profile.json()["id"] == Customer.objects.get(pk=customer_a).user_id
    prescriptions = []
    for customer_id, origin in ((customer_a, "INTERNAL"), (customer_b, "EXTERNAL")):
        response = client.post("/api/prescriptions", headers=staff, json={"customer_id": customer_id, "branch_id": body["branch_id"], "origin": origin,
            "external_professional": "Profesional de prueba" if origin == "EXTERNAL" else None, "prescribed_at": "2020-01-01", "right_sphere": "-1.50"})
        assert response.status_code == 201, response.json
        prescriptions.append(response.json["id"])
    assert client.get(f"/api/me/prescriptions/{prescriptions[0]}", headers=first).status_code == 200
    assert client.get(f"/api/me/prescriptions/{prescriptions[0]}", headers=second).status_code == 404
    assert client.get(f"/api/me/prescriptions/{prescriptions[1]}", headers=first).status_code == 404
    assert client.post("/api/me/orders", headers=second, json={**body, "items": [{"product_id": products[0].pk, "quantity": 1, "prescription_id": prescriptions[0]}]}).status_code == 404
    order = client.post("/api/me/orders", headers=first, json=body)
    assert order.status_code == 201, order.json
    assert client.get(f"/api/me/orders/{order.json['id']}", headers=second).status_code == 404
    assert client.get("/api/me/orders", headers=second).json["items"] == []
    assert client.get("/api/orders", headers=first).status_code == 403


def test_request_acceptance_reuses_payment_and_delivery_flow(portal):
    app, body, products, first, _, staff, *_ = portal
    client = app.test_client()
    response = client.post("/api/me/orders", headers=first, json=body)
    assert response.status_code == 201
    path = f"/api/orders/{response.json['id']}"
    assert InventoryMovement.objects.filter(order_item__order_id=response.json["id"]).count() == 0
    assert client.post(path + "/payments", headers=staff, json={"payments": [{"payment_method": "CASH", "amount": "200"}]}).status_code == 409
    assert client.post(path + "/accept", headers=staff, json={}).status_code == 200
    assert client.post(path + "/payments", headers=staff, json={"payments": [{"payment_method": "CASH", "amount": "100"}, {"payment_method": "QR", "amount": "100"}]}).status_code == 201
    delivered = client.post(path + "/deliver", headers=staff, json={})
    assert delivered.status_code == 200 and delivered.json["status"] == "DELIVERED", delivered.json
    own = client.get(f"/api/me/orders/{response.json['id']}", headers=first).json
    assert own["total"] == own["net_paid_amount"] == "200.00" and own["pending_amount"] == "0.00" and own["delivered_at"]
    assert set(InventoryMovement.objects.filter(order_item__order_id=own["id"]).values_list("movement_type", flat=True)) == {"RESERVE", "EXIT"}
    assert Payment.objects.filter(order_id=own["id"]).count() == 2
    stock = Inventory.objects.get(product=products[0], branch_id=body["branch_id"])
    assert stock.available_quantity == 3 and stock.reserved_quantity == 0


def test_concurrent_acceptance_reserves_only_once(portal):
    app, body, products, first, _, staff, *_ = portal
    created = app.test_client().post("/api/me/orders", headers=first, json=body).json
    responses = run_together(app, staff, [("post", f"/api/orders/{created['id']}/accept", {})] * 2, "accept_request")
    assert sorted(status for status, _ in responses) == [200, 409], responses
    assert InventoryMovement.objects.filter(order_item__order_id=created["id"], movement_type="RESERVE").count() == 1
    stock = Inventory.objects.get(product=products[0], branch_id=body["branch_id"])
    assert stock.available_quantity == 3 and stock.reserved_quantity == 2


def test_two_pending_requests_compete_for_last_unit_without_negative_stock(portal):
    app, body, products, first, second, staff, *_ = portal
    Inventory.objects.filter(product=products[0], branch_id=body["branch_id"]).update(available_quantity=1)
    body = {**body, "items": [{"product_id": products[0].pk, "quantity": 1}]}
    requests = [app.test_client().post("/api/me/orders", headers=headers, json=body) for headers in (first, second)]
    assert all(response.status_code == 201 for response in requests)
    responses = run_together(app, staff, [("post", f"/api/orders/{response.json['id']}/accept", {}) for response in requests], "accept_request")
    assert sorted(status for status, _ in responses) == [200, 409], responses
    assert sorted(Order.objects.filter(pk__in=[response.json["id"] for response in requests]).values_list("status", flat=True)) == ["PENDING_REVIEW", "REGISTERED"]
    stock = Inventory.objects.get(product=products[0], branch_id=body["branch_id"])
    assert stock.available_quantity == 0 and stock.reserved_quantity == 1


def test_accept_and_reject_cannot_both_succeed(portal):
    app, body, _, first, _, staff, *_ = portal
    created = app.test_client().post("/api/me/orders", headers=first, json=body).json
    responses = run_together(app, staff, [("post", f"/api/orders/{created['id']}/{action}", {}) for action in ("accept", "reject")], "get_order")
    assert sorted(status for status, _ in responses) == [200, 409], responses
    status = Order.objects.get(pk=created["id"]).status
    assert InventoryMovement.objects.filter(order_item__order_id=created["id"]).count() == (1 if status == "REGISTERED" else 0)


def test_failure_after_reservation_rolls_back_entire_acceptance(portal):
    app, body, products, first, _, staff, *_ = portal
    created = app.test_client().post("/api/me/orders", headers=first, json=body).json
    original = inventory.adjust_order_reservations

    def fail_after_reserving(*args, **kwargs):
        original(*args, **kwargs)
        raise BusinessRuleError("Fallo controlado después de reservar")

    with patch.object(inventory, "adjust_order_reservations", side_effect=fail_after_reserving):
        response = app.test_client().post(f"/api/orders/{created['id']}/accept", headers=staff, json={})
    assert response.status_code == 422
    assert Order.objects.get(pk=created["id"]).status == "PENDING_REVIEW"
    assert OrderItem.objects.filter(order_id=created["id"]).count() == 1
    assert InventoryMovement.objects.filter(order_item__order_id=created["id"]).count() == 0
    stock = Inventory.objects.get(product=products[0], branch_id=body["branch_id"])
    assert stock.available_quantity == 5 and stock.reserved_quantity == 0
