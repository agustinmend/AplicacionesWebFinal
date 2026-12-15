from decimal import Decimal
from unittest.mock import patch

import pytest
from sqlalchemy import insert, select, update

from app.extensions import db
from app.models.inventory import Inventory
from app.models.inventory_movement import InventoryMovement
from app.models.order import Order, OrderItem
from app.models.payment import Payment
from app.models.product import Product
from app.repositories import inventory_movements as movements
from app.repositories import payments as payment_repository
from app.services.cancellations import maximum_refundable
from test_orders import create, edit_data, headers, orders
from test_payments import pay, payment_headers
from test_manufacturing_delivery import complete, custom, deliver, management_headers, start


@pytest.fixture
def reversal_headers(token_factory):
    return {"Authorization": "Bearer " + token_factory(permissions=["cancel:orders", "create:refunds", "read:costs"])}


def cancel(client, order, headers, data=None):
    return client.post(f"/api/orders/{order['id']}/cancel", headers=headers, json={} if data is None else data)


def refund(client, order, headers, amount="100", method="CASH", **values):
    return client.post(f"/api/orders/{order['id']}/refunds", headers=headers,
                       json={"payment_method": method, "amount": amount, **values})


def material_order(orders, headers, payment_headers, management_headers):
    client, connection, ids = orders
    connection.execute(update(Product).where(Product.id == ids["products"][0]).values(cost=90))
    order = create(orders, headers, items=[
        {"product_id": ids["products"][0], "quantity": 2},
        {"product_id": ids["products"][1], "quantity": 1, "prescription_id": ids["prescription"]},
        {"product_id": ids["products"][4], "quantity": 1},
    ])
    assert pay(client, order["id"], payment_headers, ("CASH", "500")).status_code == 201
    assert start(client, order, management_headers).status_code == 200
    return order


@pytest.mark.parametrize("paid,cost,refunded,expected", [("500", "0", "0", "500.00"), ("500", "180", "0", "320.00"),
    ("500", "180", "200", "120.00"), ("500", "180", "320", "0.00"), ("100", "150", "0", "0.00"),
    ("0", "0", "0", "0.00"), ("100.005", "1", "0", "99.01")])
def test_rn06_decimal_formula(paid, cost, refunded, expected):
    result = maximum_refundable(Decimal(paid), Decimal(cost), Decimal(refunded))
    assert isinstance(result, Decimal) and str(result) == expected


@pytest.mark.parametrize("state", ["REGISTERED", "CONFIRMED", "IN_MANUFACTURING", "READY"])
def test_cancel_all_allowed_states(orders, headers, payment_headers, management_headers, reversal_headers, state):
    client, connection, ids = orders
    if state in ("IN_MANUFACTURING", "READY"):
        order = custom(orders, headers, payment_headers)
        assert start(client, order, management_headers).status_code == 200
        if state == "READY":
            assert complete(client, order, management_headers).status_code == 200
    else:
        order = create(orders, headers)
        if state == "CONFIRMED":
            assert pay(client, order["id"], payment_headers, ("QR", "200")).status_code == 201
    before_items = connection.execute(select(OrderItem).order_by(OrderItem.id)).mappings().all()
    before_payments = connection.execute(select(Payment).order_by(Payment.id)).mappings().all()
    preview = client.get(f"/api/orders/{order['id']}/cancellation-preview", headers=reversal_headers)
    assert preview.status_code == 200, preview.json
    assert preview.json["status"] == state and preview.json["manufacturing_started"] == (state in ("IN_MANUFACTURING", "READY"))
    assert client.get(f"/api/orders/{order['id']}", headers=headers).json["status"] == state
    result = cancel(client, order, reversal_headers)
    assert result.status_code == 200, result.json
    updated = result.json["order"]
    assert updated["status"] == "CANCELLED" and updated["delivered_at"] is None and updated["pending_amount"] == "0.00"
    assert updated["total"] == order["total"] and updated["discount_amount"] == order["discount_amount"]
    assert all(item["reserved_quantity"] == 0 for item in updated["items"])
    assert connection.execute(select(OrderItem).order_by(OrderItem.id)).mappings().all() == before_items
    assert connection.execute(select(Payment).order_by(Payment.id)).mappings().all() == before_payments
    assert cancel(client, order, reversal_headers).status_code == 409
    assert client.put(f"/api/orders/{order['id']}", headers=headers, json=edit_data(order)).status_code == 409
    assert pay(client, order["id"], payment_headers, ("CASH", "1")).status_code == 409
    assert start(client, order, management_headers).status_code == complete(client, order, management_headers).status_code == deliver(client, order, management_headers).status_code == 409


@pytest.mark.parametrize("state", ["PENDING_REVIEW", "REJECTED", "DELIVERED", "CANCELLED"])
def test_forbidden_cancellation_states_do_not_release(orders, headers, reversal_headers, state):
    order = create(orders, headers)
    connection = orders[1]
    connection.execute(update(Order).where(Order.id == order["id"]).values(status=state))
    assert orders[0].get(f"/api/orders/{order['id']}/cancellation-preview", headers=reversal_headers).status_code == 409
    assert cancel(orders[0], order, reversal_headers).status_code == 409
    assert connection.execute(select(InventoryMovement.id).where(InventoryMovement.movement_type == "RELEASE")).all() == []


def test_consumed_cost_and_releases_are_historical_own_and_independent_of_external_cost(orders, headers, payment_headers, management_headers, reversal_headers):
    client, connection, ids = orders
    order = material_order(orders, headers, payment_headers, management_headers)
    other = custom(orders, headers, payment_headers)
    assert start(client, other, management_headers).status_code == 200
    connection.execute(update(Product).where(Product.id.in_(ids["products"])).values(cost=900, sale_price=999))
    original_movements = connection.execute(select(InventoryMovement).order_by(InventoryMovement.id)).mappings().all()
    preview = client.get(f"/api/orders/{order['id']}/cancellation-preview", headers=reversal_headers).json
    assert preview["consumed_material_cost"] == "180.00" and preview["maximum_refundable"] == "320.00"
    assert preview["paid_amount"] == "500.00" and preview["total"] == "800.00"
    assert preview["releasable_items"] == [{"order_item_id": order["items"][2]["id"], "product_name": "Producto pedidos 4", "quantity": 1}]
    assert connection.execute(select(InventoryMovement).order_by(InventoryMovement.id)).mappings().all() == original_movements
    response = cancel(client, order, reversal_headers)
    assert response.status_code == 200, response.json
    assert response.json["order"]["manufacturing_cost"] == "150.00"
    summary = client.get(f"/api/orders/{order['id']}/refund-summary", headers=reversal_headers).json
    assert summary["consumed_material_cost"] == "180.00" and summary["maximum_refundable"] == "320.00"
    released = connection.execute(select(InventoryMovement).where(InventoryMovement.order_item_id == order["items"][2]["id"], InventoryMovement.movement_type == "RELEASE")).mappings().one()
    assert released["quantity"] == 1 and released["unit_cost"] == Decimal("50") and released["from_reserved"]
    assert released["performed_by_id"] == ids["user"]
    assert connection.execute(select(InventoryMovement.id).where(InventoryMovement.order_item_id == order["items"][0]["id"], InventoryMovement.movement_type == "RELEASE")).all() == []
    material = connection.execute(select(Inventory).where(Inventory.product_id == ids["products"][0], Inventory.branch_id == ids["branch_id"])).mappings().one()
    accessory = connection.execute(select(Inventory).where(Inventory.product_id == ids["products"][4], Inventory.branch_id == ids["branch_id"])).mappings().one()
    assert material["available_quantity"] == 16 and material["reserved_quantity"] == 0
    assert accessory["available_quantity"] == 17 and accessory["reserved_quantity"] == 3
    assert client.get(f"/api/orders/{other['id']}", headers=headers).json["items"][2]["reserved_quantity"] == 3


def test_partial_refunds_up_to_exact_limit_preserve_payments_and_no_debt(orders, headers, payment_headers, management_headers, reversal_headers):
    client, connection, _ = orders
    order = material_order(orders, headers, payment_headers, management_headers)
    assert cancel(client, order, reversal_headers).status_code == 200
    before = connection.execute(select(Payment).where(Payment.transaction_type == "PAYMENT")).mappings().all()
    first = refund(client, order, reversal_headers, "200", "CASH")
    assert first.status_code == 201 and first.json["refund_summary"]["maximum_refundable"] == "120.00", first.json
    assert refund(client, order, reversal_headers, "120.01", "QR").status_code == 422
    second = refund(client, order, reversal_headers, "120", "QR")
    assert second.status_code == 201 and second.json["refund_summary"]["maximum_refundable"] == "0.00"
    assert second.json["refund"]["transaction_type"] == "REFUND" and second.json["refund"]["created_at"].endswith("Z")
    assert second.json["order"]["paid_amount"] == "500.00" and second.json["order"]["refunded_amount"] == "320.00"
    assert second.json["order"]["net_paid_amount"] == "180.00" and second.json["order"]["pending_amount"] == "0.00"
    assert refund(client, order, reversal_headers, "0.01").status_code == 422
    assert connection.execute(select(Payment).where(Payment.transaction_type == "PAYMENT")).mappings().all() == before
    history = client.get(f"/api/orders/{order['id']}/payments?limit=2", headers=payment_headers).json
    assert history["pagination"]["total"] == 3 and [row["transaction_type"] for row in history["items"]] == ["REFUND", "REFUND"]
    assert client.get("/api/orders", headers=headers).json["items"][0]["pending_amount"] == "0.00"


def test_before_manufacturing_can_refund_all_received(orders, headers, payment_headers, reversal_headers):
    client = orders[0]
    order = create(orders, headers)
    assert pay(client, order["id"], payment_headers, ("CASH", "50"), ("QR", "150")).status_code == 201
    assert cancel(client, order, reversal_headers).json["refund_summary"]["maximum_refundable"] == "200.00"
    result = refund(client, order, reversal_headers, "200")
    assert result.status_code == 201 and result.json["order"]["net_paid_amount"] == "0.00"
    assert result.json["refund_summary"]["consumed_material_cost"] == "0.00"


def test_cost_above_payments_does_not_generate_debt(orders, headers, payment_headers, management_headers, reversal_headers):
    orders[1].execute(update(Product).where(Product.id == orders[2]["products"][0]).values(cost=400))
    order = custom(orders, headers, payment_headers)
    assert start(orders[0], order, management_headers).status_code == 200
    result = cancel(orders[0], order, reversal_headers)
    assert result.json["refund_summary"]["consumed_material_cost"] == "800.00"
    assert result.json["refund_summary"]["maximum_refundable"] == result.json["order"]["pending_amount"] == "0.00"
    assert refund(orders[0], order, reversal_headers, "1").status_code == 422


@pytest.mark.parametrize("amount,method,extra", [("0", "CASH", {}), ("-1", "QR", {}), ("NaN", "CASH", {}),
    ("Infinity", "CASH", {}), (True, "QR", {}), ("abc", "CASH", {}), ("10000000000", "QR", {}),
    ("1", "CARD", {}), ("1", "CASH", {"transaction_type": "PAYMENT"}), ("1", "QR", {"created_at": "2000-01-01"}),
    ("1", "CASH", {"consumed_material_cost": "0"})])
def test_invalid_refunds_never_persist(orders, headers, payment_headers, reversal_headers, amount, method, extra):
    order = create(orders, headers)
    assert pay(orders[0], order["id"], payment_headers, ("CASH", "200")).status_code == 201
    assert cancel(orders[0], order, reversal_headers).status_code == 200
    assert refund(orders[0], order, reversal_headers, amount, method, **extra).status_code == 400
    assert orders[1].execute(select(Payment.id).where(Payment.transaction_type == "REFUND")).all() == []


def test_refund_requires_cancellation_and_received_payment(orders, headers, reversal_headers):
    order = create(orders, headers)
    assert refund(orders[0], order, reversal_headers).status_code == 409
    assert orders[0].get(f"/api/orders/{order['id']}/refund-summary", headers=reversal_headers).status_code == 409
    assert cancel(orders[0], order, reversal_headers).status_code == 200
    assert orders[0].get(f"/api/orders/{order['id']}/refund-summary", headers=reversal_headers).json["maximum_refundable"] == "0.00"
    assert refund(orders[0], order, reversal_headers).status_code == 422


@pytest.mark.parametrize("data", [{"status": "CANCELLED"}, {"reason": "No procede"}, {"deduction": "0"}, [], "cancel", False])
def test_cancel_rejects_unapproved_input(orders, headers, reversal_headers, data):
    order = create(orders, headers)
    assert cancel(orders[0], order, reversal_headers, data).status_code == 400
    assert orders[0].get(f"/api/orders/{order['id']}", headers=headers).json["status"] == "REGISTERED"


def test_authorization_costs_and_clinical_privacy(orders, headers, reversal_headers, token_factory):
    client = orders[0]
    order = create(orders, headers)
    for method, suffix, body in [("get", "cancellation-preview", None), ("post", "cancel", {}),
                                 ("get", "refund-summary", None), ("post", "refunds", {"amount": "1", "payment_method": "QR"})]:
        path = f"/api/orders/{order['id']}/{suffix}"
        assert getattr(client, method)(path, json=body).status_code == 401
        for permissions in (["read:orders", "create:payments"], []):
            limited = {"Authorization": "Bearer " + token_factory(permissions=permissions)}
            assert getattr(client, method)(path, headers=limited, json=body).status_code == 403
    limited = {"Authorization": "Bearer " + token_factory(permissions=["cancel:orders", "create:refunds"])}
    preview = client.get(f"/api/orders/{order['id']}/cancellation-preview", headers=limited)
    assert preview.status_code == 200 and "consumed_material_cost" not in preview.json
    result = cancel(client, order, limited)
    assert result.status_code == 200 and "consumed_material_cost" not in result.json["refund_summary"]
    assert "manufacturing_cost" not in result.json["order"] and "unit_cost" not in result.json["order"]["items"][0]
    assert "right_sphere" not in str(result.json) and "prescribed_at" not in str(result.json)
    summary = client.get(f"/api/orders/{order['id']}/refund-summary", headers=limited)
    assert "consumed_material_cost" not in summary.json


def test_no_movements_for_untracked_products(orders, headers, reversal_headers):
    ids = orders[2]
    order = create(orders, headers, items=[{"product_id": ids["products"][3], "quantity": 1}])
    preview = orders[0].get(f"/api/orders/{order['id']}/cancellation-preview", headers=reversal_headers).json
    assert preview["releasable_items"] == []
    assert cancel(orders[0], order, reversal_headers).status_code == 200
    assert orders[1].execute(select(InventoryMovement.id)).all() == []


def test_external_manufacturing_without_internal_materials_keeps_full_refund_limit(orders, headers, payment_headers, management_headers, reversal_headers):
    client, connection, ids = orders
    order = create(orders, headers, items=[{"product_id": ids["products"][3], "quantity": 1}])
    assert pay(client, order["id"], payment_headers, ("QR", "100")).status_code == 201
    assert start(client, order, management_headers, consumptions=[]).status_code == 200
    preview = client.get(f"/api/orders/{order['id']}/cancellation-preview", headers=reversal_headers).json
    assert preview["manufacturing_started"] and preview["consumed_material_cost"] == "0.00" and preview["maximum_refundable"] == "100.00"
    assert cancel(client, order, reversal_headers).status_code == 200
    summary = client.get(f"/api/orders/{order['id']}/refund-summary", headers=reversal_headers).json
    assert summary["consumed_material_cost"] == "0.00" and "manufacturing_started" not in summary
    assert refund(client, order, reversal_headers, "100").status_code == 201
    assert connection.execute(select(InventoryMovement.id)).all() == []


def test_cancel_rolls_back_stock_movements_and_status(orders, headers, reversal_headers):
    client, connection, _ = orders
    order = create(orders, headers)
    before = client.get(f"/api/orders/{order['id']}", headers=headers).json
    stock_before = connection.execute(select(Inventory).order_by(Inventory.id)).mappings().all()
    original = movements.add_movement
    def fail(*args, **kwargs):
        original(*args, **kwargs)
        db.session.flush()
        raise RuntimeError("Fallo después de liberar")
    with patch.object(movements, "add_movement", side_effect=fail):
        assert cancel(client, order, reversal_headers).status_code == 500
    assert client.get(f"/api/orders/{order['id']}", headers=headers).json == before
    assert connection.execute(select(Inventory).order_by(Inventory.id)).mappings().all() == stock_before
    assert connection.execute(select(InventoryMovement.id).where(InventoryMovement.movement_type == "RELEASE")).all() == []


def test_refund_rolls_back_inserted_transaction(orders, headers, payment_headers, reversal_headers):
    order = create(orders, headers)
    assert pay(orders[0], order["id"], payment_headers, ("CASH", "200")).status_code == 201
    assert cancel(orders[0], order, reversal_headers).status_code == 200
    original = payment_repository.add_refund
    def fail(*args, **kwargs):
        original(*args, **kwargs)
        db.session.flush()
        raise RuntimeError("Fallo después de insertar REFUND")
    with patch.object(payment_repository, "add_refund", side_effect=fail):
        assert refund(orders[0], order, reversal_headers).status_code == 500
    assert orders[1].execute(select(Payment.id).where(Payment.transaction_type == "REFUND")).all() == []
    assert orders[0].get(f"/api/orders/{order['id']}/refund-summary", headers=reversal_headers).json["maximum_refundable"] == "200.00"


def test_ambiguous_exits_do_not_return_goods(orders, headers, reversal_headers):
    order = create(orders, headers)
    connection, ids = orders[1:]
    inventory_id = connection.execute(select(Inventory.id).where(Inventory.product_id == ids["products"][0], Inventory.branch_id == ids["branch_id"])).scalar_one()
    connection.execute(insert(InventoryMovement).values(inventory_id=inventory_id, order_item_id=order["items"][0]["id"],
        movement_type="EXIT", from_reserved=False, quantity=1, unit_cost=50, performed_by_id=ids["user"]))
    assert cancel(orders[0], order, reversal_headers).status_code == 409
    assert connection.execute(select(InventoryMovement.id).where(InventoryMovement.movement_type == "RELEASE")).all() == []


@pytest.mark.parametrize("suffix,method,body", [("cancellation-preview", "get", None), ("cancel", "post", {}),
    ("refund-summary", "get", None), ("refunds", "post", {"amount": "1", "payment_method": "QR"})])
def test_missing_orders(orders, reversal_headers, suffix, method, body):
    assert getattr(orders[0], method)(f"/api/orders/9223372036854775807/{suffix}", headers=reversal_headers, json=body).status_code == 404


@pytest.mark.parametrize("kind", ["DEFECT", "LOSS"])
def test_previous_unavailable_units_are_not_returned(orders, headers, reversal_headers, kind):
    client, connection, ids = orders
    order = create(orders, headers)
    inventory_id = connection.execute(select(Inventory.id).where(Inventory.product_id == ids["products"][0], Inventory.branch_id == ids["branch_id"])).scalar_one()
    connection.execute(update(Inventory).where(Inventory.id == inventory_id).values(available_quantity=17, defective_quantity=1 if kind == "DEFECT" else 0))
    connection.execute(insert(InventoryMovement).values(inventory_id=inventory_id, movement_type=kind, from_reserved=False,
        quantity=1, unit_cost=50, performed_by_id=ids["user"], reason="Ajuste previo"))
    assert cancel(client, order, reversal_headers).status_code == 200
    stock = connection.execute(select(Inventory).where(Inventory.id == inventory_id)).mappings().one()
    assert stock["available_quantity"] == 19 and stock["reserved_quantity"] == 0
    assert stock["defective_quantity"] == (1 if kind == "DEFECT" else 0)


def test_partial_consumption_only_releases_remaining_same_item(orders, headers, payment_headers, management_headers, reversal_headers):
    order = custom(orders, headers, payment_headers)
    assert start(orders[0], order, management_headers, consumptions=[{"order_item_id": order["items"][0]["id"], "quantity": 1}]).status_code == 200
    result = cancel(orders[0], order, reversal_headers)
    assert result.status_code == 200 and result.json["refund_summary"]["consumed_material_cost"] == "50.00"
    item = result.json["order"]["items"][0]
    assert item["reserved_quantity"] == 0 and item["consumed_quantity"] == 1
    releases = orders[1].execute(select(InventoryMovement.quantity).where(InventoryMovement.order_item_id == item["id"], InventoryMovement.movement_type == "RELEASE")).scalars().all()
    assert releases == [1]


@pytest.mark.parametrize("kind", ["DEFECT", "LOSS"])
def test_reserved_unusable_units_are_excluded_from_release(orders, headers, reversal_headers, kind):
    client, connection, ids = orders
    order = create(orders, headers)
    inventory_id = connection.execute(select(Inventory.id).where(Inventory.product_id == ids["products"][0], Inventory.branch_id == ids["branch_id"])).scalar_one()
    connection.execute(update(Inventory).where(Inventory.id == inventory_id).values(reserved_quantity=1, defective_quantity=1 if kind == "DEFECT" else 0))
    connection.execute(insert(InventoryMovement).values(inventory_id=inventory_id, order_item_id=order["items"][0]["id"],
        movement_type=kind, from_reserved=True, quantity=1, unit_cost=50, performed_by_id=ids["user"]))
    preview = client.get(f"/api/orders/{order['id']}/cancellation-preview", headers=reversal_headers)
    assert preview.status_code == 200 and preview.json["releasable_items"][0]["quantity"] == 1
    result = cancel(client, order, reversal_headers)
    assert result.status_code == 200 and result.json["order"]["items"][0]["reserved_quantity"] == 0
    stock = connection.execute(select(Inventory).where(Inventory.id == inventory_id)).mappings().one()
    assert stock["available_quantity"] == 19 and stock["reserved_quantity"] == 0
    assert stock["defective_quantity"] == (1 if kind == "DEFECT" else 0)
    released = connection.execute(select(InventoryMovement.quantity).where(InventoryMovement.movement_type == "RELEASE")).scalars().all()
    assert released == [1]
