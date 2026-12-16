from decimal import Decimal

import pytest

from core.models import Inventory, InventoryMovement, Order, Payment
from test_orders_concurrency import commercial
from test_payments_fulfillment_concurrency import pay, setup_order, together

pytestmark = pytest.mark.django_db(transaction=True)


def setup_reversal(commercial, token_factory):
    app, _, order, data = setup_order(commercial, token_factory)
    headers = {"Authorization": "Bearer " + token_factory(permissions=["read:orders", "cancel:orders", "create:refunds", "create:payments", "deliver:orders"])}
    return app, headers, order, data


def test_concurrent_cancellations_release_once(commercial, token_factory):
    app, headers, order, data = setup_reversal(commercial, token_factory)
    responses = together(app, headers, [("post", f"/api/orders/{order['id']}/cancel", {})] * 2)
    assert sorted(status for status, _ in responses) == [200, 409], responses
    assert Order.objects.get(pk=order["id"]).status == "CANCELLED"
    released = InventoryMovement.objects.filter(order_item__order_id=order["id"], movement_type="RELEASE")
    assert released.count() == 1 and released.get().quantity == 4
    stock = Inventory.objects.get(product_id=data["items"][0]["product_id"], branch_id=data["branch_id"])
    assert stock.available_quantity == 5 and stock.reserved_quantity == 0
    assert Payment.objects.filter(order_id=order["id"]).count() == 0


def test_concurrent_refunds_never_exceed_limit(commercial, token_factory):
    app, headers, order, _ = setup_reversal(commercial, token_factory)
    assert pay(app, headers, order["id"], "400").status_code == 201
    assert app.test_client().post(f"/api/orders/{order['id']}/cancel", headers=headers, json={}).status_code == 200
    body = {"payment_method": "QR", "amount": "300"}
    responses = together(app, headers, [("post", f"/api/orders/{order['id']}/refunds", body)] * 2)
    assert sorted(status for status, _ in responses) == [201, 422], responses
    refunds = Payment.objects.filter(order_id=order["id"], transaction_type="REFUND")
    assert refunds.count() == 1 and refunds.get().amount == Decimal("300")
    received = Payment.objects.filter(order_id=order["id"], transaction_type="PAYMENT")
    assert received.count() == 1 and received.get().amount == Decimal("400")


def test_cancellation_and_delivery_share_order_lock(commercial, token_factory):
    app, headers, order, data = setup_reversal(commercial, token_factory)
    assert pay(app, headers, order["id"], "400").status_code == 201
    responses = together(app, headers, [("post", f"/api/orders/{order['id']}/cancel", {}), ("post", f"/api/orders/{order['id']}/deliver", {})])
    assert sorted(status for status, _ in responses) == [200, 409], responses
    persisted = Order.objects.get(pk=order["id"])
    assert persisted.status in ("CANCELLED", "DELIVERED")
    release = InventoryMovement.objects.filter(order_item__order_id=order["id"], movement_type="RELEASE")
    exits = InventoryMovement.objects.filter(order_item__order_id=order["id"], movement_type="EXIT")
    assert release.count() + exits.count() == 1
    stock = Inventory.objects.get(product_id=data["items"][0]["product_id"], branch_id=data["branch_id"])
    assert stock.reserved_quantity == 0
    assert stock.available_quantity == (5 if persisted.status == "CANCELLED" else 1)
    assert bool(persisted.delivered_at) == (persisted.status == "DELIVERED")


def test_payment_and_cancellation_keep_received_money_and_state(commercial, token_factory):
    app, headers, order, _ = setup_reversal(commercial, token_factory)
    responses = together(app, headers, [("post", f"/api/orders/{order['id']}/payments", {"payments": [{"payment_method": "CASH", "amount": "200"}]}),
                                       ("post", f"/api/orders/{order['id']}/cancel", {})])
    assert sorted(status for status, _ in responses) in ([200, 201], [200, 409]), responses
    assert Order.objects.get(pk=order["id"]).status == "CANCELLED"
    rows = list(Payment.objects.filter(order_id=order["id"]))
    assert len(rows) in (0, 1)
    if rows:
        assert rows[0].transaction_type == "PAYMENT" and rows[0].amount == Decimal("200")
    summary = app.test_client().get(f"/api/orders/{order['id']}/refund-summary", headers=headers)
    assert summary.status_code == 200
    assert Decimal(summary.json["maximum_refundable"]) == sum((row.amount for row in rows), Decimal("0"))
