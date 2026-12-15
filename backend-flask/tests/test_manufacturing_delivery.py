from decimal import Decimal
from unittest.mock import patch

import pytest
from sqlalchemy import insert, select, update

from app.extensions import db
from app.models.inventory import Inventory
from app.models.commercial_policy import CommercialPolicy
from app.models.inventory_movement import InventoryMovement
from app.models.order import Order, OrderItem
from app.models.payment import Payment
from app.models.prescription import Prescription
from app.models.product import Product
from app.repositories import inventory_movements as movement_repository
from test_orders import body, create, edit_data, headers, orders
from test_payments import pay, payment_headers


@pytest.fixture
def management_headers(token_factory):
    return {"Authorization": "Bearer " + token_factory(permissions=["read:orders", "manufacture:orders", "deliver:orders", "read:costs"])}


def custom(orders, headers, payment_headers):
    ids = orders[2]
    created = create(orders, headers, items=[
        {"product_id": ids["products"][0], "quantity": 2},
        {"product_id": ids["products"][1], "quantity": 1, "prescription_id": ids["prescription"]},
        {"product_id": ids["products"][4], "quantity": 3},
    ])
    assert pay(orders[0], created["id"], payment_headers, ("CASH", "600")).status_code == 201
    return created


def start(client, order, headers, **values):
    return client.post(f"/api/orders/{order['id']}/manufacturing/start", headers=headers, json={"consumptions": [{"order_item_id": order["items"][0]["id"], "quantity": 2}], "manufacturing_cost": "150", **values})


def complete(client, order, headers, **values):
    return client.post(f"/api/orders/{order['id']}/manufacturing/complete", headers=headers, json={"manufacturing_cost": "180", **values})


def deliver(client, order, headers, **values):
    return client.post(f"/api/orders/{order['id']}/deliver", headers=headers, json=values)


def test_manufacturing_explicit_materials_historical_cost_and_ready_without_full_payment(orders, headers, payment_headers, management_headers):
    client, connection, ids = orders
    created = custom(orders, headers, payment_headers)
    connection.execute(update(Product).where(Product.id == ids["products"][0]).values(cost=900))
    result = start(client, created, management_headers)
    assert result.status_code == 200 and result.json["status"] == "IN_MANUFACTURING", result.json
    assert result.json["manufacturing_cost"] == "150.00"
    assert result.json["items"][0]["consumed_quantity"] == 2 and result.json["items"][0]["reserved_quantity"] == 0
    movement = connection.execute(select(InventoryMovement).where(InventoryMovement.movement_type == "EXIT")).mappings().one()
    assert movement["quantity"] == 2 and movement["unit_cost"] == Decimal("50") and movement["from_reserved"]
    assert movement["order_item_id"] == created["items"][0]["id"] and movement["performed_by_id"] == ids["user"]
    result = complete(client, created, management_headers)
    assert result.status_code == 200 and result.json["status"] == "READY"
    assert result.json["manufacturing_cost"] == "180.00" and result.json["pending_amount"] == "600.00"
    assert result.json["total"] == "1200.00"
    assert start(client, created, management_headers).status_code == complete(client, created, management_headers).status_code == 409


def test_delivery_only_consumes_remaining_accessories_and_preserves_other_orders(orders, headers, payment_headers, management_headers):
    client, connection, ids = orders
    created = custom(orders, headers, payment_headers)
    other = create(orders, headers, items=[{"product_id": ids["products"][0], "quantity": 4}])
    assert start(client, created, management_headers).status_code == 200
    assert complete(client, created, management_headers).status_code == 200
    assert deliver(client, created, management_headers).status_code == 422
    assert pay(client, created["id"], payment_headers, ("QR", "600")).status_code == 201
    result = deliver(client, created, management_headers)
    assert result.status_code == 200 and result.json["status"] == "DELIVERED" and result.json["delivered_at"].endswith("Z"), result.json
    assert all(item["reserved_quantity"] == 0 for item in result.json["items"])
    material = connection.execute(select(Inventory).where(Inventory.product_id == ids["products"][0], Inventory.branch_id == ids["branch_id"])).mappings().one()
    accessory = connection.execute(select(Inventory).where(Inventory.product_id == ids["products"][4], Inventory.branch_id == ids["branch_id"])).mappings().one()
    assert material["available_quantity"] == 14 and material["reserved_quantity"] == 4
    assert accessory["available_quantity"] == 17 and accessory["reserved_quantity"] == 0
    exits = connection.execute(select(InventoryMovement.order_item_id, InventoryMovement.quantity).where(InventoryMovement.movement_type == "EXIT")).all()
    assert sorted(exits) == sorted([(created["items"][0]["id"], 2), (created["items"][2]["id"], 3)])
    assert deliver(client, created, management_headers).status_code == 409
    assert client.get(f"/api/orders/{other['id']}", headers=headers).json["items"][0]["reserved_quantity"] == 4


@pytest.mark.parametrize("consumptions", [[{"order_item_id": 9223372036854775807, "quantity": 1}], [{"order_item_id": "material", "quantity": 3}], [{"order_item_id": "service", "quantity": 1}], [{"order_item_id": "material", "quantity": -1}], [{"order_item_id": "material", "quantity": 1.5}], [{"order_item_id": "material", "quantity": 1}, {"order_item_id": "material", "quantity": 1}]])
def test_invalid_consumption_never_borrows_other_reservations(orders, headers, payment_headers, management_headers, consumptions):
    created = custom(orders, headers, payment_headers)
    ids = {"material": created["items"][0]["id"], "service": created["items"][1]["id"]}
    data = [{**row, "order_item_id": ids.get(row["order_item_id"], row["order_item_id"])} for row in consumptions]
    response = start(orders[0], created, management_headers, consumptions=data)
    assert response.status_code in (400, 409, 422), response.json
    assert orders[1].execute(select(InventoryMovement.id).where(InventoryMovement.movement_type == "EXIT")).all() == []
    assert orders[0].get(f"/api/orders/{created['id']}", headers=headers).json["status"] == "CONFIRMED"


@pytest.mark.parametrize("cost", ["-1", "NaN", "Infinity", True, "abc", "10000000000"])
def test_invalid_costs_rollback(orders, headers, payment_headers, management_headers, cost):
    created = custom(orders, headers, payment_headers)
    assert start(orders[0], created, management_headers, manufacturing_cost=cost).status_code == 400
    assert orders[0].get(f"/api/orders/{created['id']}", headers=headers).json["status"] == "CONFIRMED"


def test_prescriptions_and_own_reservations_are_revalidated(orders, headers, payment_headers, management_headers):
    client, connection, ids = orders
    created = custom(orders, headers, payment_headers)
    wrong = connection.execute(insert(Prescription).values(customer_id=ids["other_customer"], branch_id=ids["branch_id"], registered_by_id=ids["user"], origin="EXTERNAL", prescribed_at="2000-01-01", right_sphere=1).returning(Prescription.id)).scalar_one()
    clinical_item = created["items"][1]["id"]
    connection.execute(update(OrderItem).where(OrderItem.id == clinical_item).values(prescription_id=wrong))
    assert start(client, created, management_headers).status_code == 422
    connection.execute(update(OrderItem).where(OrderItem.id == clinical_item).values(prescription_id=ids["prescription"]))
    connection.execute(update(Inventory).where(Inventory.product_id == ids["products"][0], Inventory.branch_id == ids["branch_id"]).values(reserved_quantity=1))
    assert start(client, created, management_headers).status_code == 409


def test_direct_sale_requires_full_payment_and_no_manufacturing(orders, headers, payment_headers, management_headers):
    client, connection, ids = orders
    created = create(orders, headers)
    assert start(client, created, management_headers).status_code == 409
    assert deliver(client, created, management_headers).status_code == 422
    pay(client, created["id"], payment_headers, ("CASH", "200"))
    assert deliver(client, created, management_headers).status_code == 422
    pay(client, created["id"], payment_headers, ("CASH", "200"))
    response = deliver(client, created, management_headers)
    assert response.status_code == 200 and response.json["status"] == "DELIVERED"
    assert response.json["items"][0]["reserved_quantity"] == 0 and response.json["items"][0]["consumed_quantity"] == 2
    assert deliver(client, created, management_headers).status_code == 409


def test_custom_without_internal_materials_and_partial_explicit_consumption(orders, headers, payment_headers, management_headers):
    client, connection, ids = orders
    created = custom(orders, headers, payment_headers)
    response = start(client, created, management_headers, consumptions=[{"order_item_id": created["items"][0]["id"], "quantity": 1}])
    assert response.status_code == 200 and response.json["items"][0]["reserved_quantity"] == 1
    complete(client, created, management_headers)
    pay(client, created["id"], payment_headers, ("CASH", "600"))
    assert deliver(client, created, management_headers).status_code == 200
    service = create(orders, headers, items=[{"product_id": ids["products"][1], "quantity": 1, "prescription_id": ids["prescription"]}])
    pay(client, service["id"], payment_headers, ("QR", "100"))
    assert start(client, service, management_headers, consumptions=[]).status_code == 200
    assert complete(client, service, management_headers, manufacturing_cost="0").status_code == 200


def test_rejects_start_without_deposit_and_ordinary_edits_after_start(orders, headers, payment_headers, management_headers):
    client, connection, ids = orders
    created = create(orders, headers, items=[{"product_id": ids["products"][1], "quantity": 1, "prescription_id": ids["prescription"]}])
    assert start(client, created, management_headers, consumptions=[]).status_code == 409
    connection.execute(update(Order).where(Order.id == created["id"]).values(status="CONFIRMED"))
    assert start(client, created, management_headers, consumptions=[]).status_code == 422
    pay(client, created["id"], payment_headers, ("CASH", "100"))
    assert start(client, created, management_headers, consumptions=[]).status_code == 200
    assert client.put(f"/api/orders/{created['id']}", headers=headers, json=edit_data(created)).status_code == 409
    assert deliver(client, created, management_headers).status_code == 409


def test_lifecycle_permissions_arbitrary_fields_and_duplicate_states(orders, headers, payment_headers, management_headers):
    client, connection, ids = orders
    created = custom(orders, headers, payment_headers)
    for suffix in ["manufacturing/start", "manufacturing/complete", "deliver"]:
        path = f"/api/orders/{created['id']}/{suffix}"
        assert client.post(path).status_code == 401
        assert client.post(path, headers=headers).status_code == 403
        assert client.post(path, headers=management_headers, json={"status": "DELIVERED"}).status_code == 400
    assert complete(client, created, management_headers).status_code == 409
    assert client.post(f"/api/orders/{created['id']}/manufacturing/start", headers=management_headers, json={"manufacturing_cost": "10"}).status_code == 400


def test_failure_after_exit_rolls_back_cost_stock_and_state(orders, headers, payment_headers, management_headers):
    created = custom(orders, headers, payment_headers)
    original = movement_repository.add_movement
    def fail(*args, **kwargs):
        original(*args, **kwargs)
        db.session.flush()
        raise RuntimeError("Fallo controlado después del consumo")
    before = orders[0].get(f"/api/orders/{created['id']}", headers=management_headers).json
    with patch.object(movement_repository, "add_movement", side_effect=fail):
        assert start(orders[0], created, management_headers).status_code == 500
    assert orders[0].get(f"/api/orders/{created['id']}", headers=management_headers).json == before


def test_zero_total_custom_order_completes_without_fake_payments(orders, headers, management_headers):
    client, connection, ids = orders
    connection.execute(update(CommercialPolicy).values(receptionist_max_discount=200))
    created = create(orders, headers, items=[{"product_id": ids["products"][1], "quantity": 1, "prescription_id": ids["prescription"]}], discount={"mode": "NEGOTIATED", "amount": "200", "reason": "Beneficio autorizado"})
    assert created["status"] == "CONFIRMED"
    assert start(client, created, management_headers, consumptions=[]).status_code == 200
    assert complete(client, created, management_headers).status_code == 200
    assert deliver(client, created, management_headers).status_code == 200
    assert connection.execute(select(Payment.id)).all() == []
    assert connection.execute(select(InventoryMovement.id)).all() == []
