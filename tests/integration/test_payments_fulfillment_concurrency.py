from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier
from unittest.mock import patch

import pytest
from django.db import connections

from app.services import orders as order_service
from core.models import Inventory, InventoryMovement, Order, OrderItem, Payment, Product
from test_orders_concurrency import commercial

pytestmark = pytest.mark.django_db(transaction=True)


def setup_order(commercial, token_factory, custom=False):
    app, _, data, products = commercial
    if custom:
        Product.objects.filter(pk=products[0].pk).update(requires_manufacturing=True)
    headers = {"Authorization": "Bearer " + token_factory(permissions=["create:orders", "read:orders", "update:orders", "create:payments", "read:payments", "manufacture:orders", "deliver:orders"])}
    response = app.test_client().post("/api/orders", headers=headers, json=data)
    assert response.status_code == 201, response.json
    return app, headers, response.json, data


def together(app, headers, calls):
    barrier = Barrier(2)
    original = order_service.get_order
    def lock_together(*args, **kwargs):
        barrier.wait(timeout=10)
        return original(*args, **kwargs)
    def request(call):
        method, path, body = call
        try:
            response = getattr(app.test_client(), method)(path, headers=headers, json=body)
            return response.status_code, response.json
        finally:
            connections.close_all()
    with patch.object(order_service, "get_order", side_effect=lock_together), ThreadPoolExecutor(max_workers=2) as executor:
        return list(executor.map(request, calls))


def pay(app, headers, order_id, amount):
    return app.test_client().post(f"/api/orders/{order_id}/payments", headers=headers, json={"payments": [{"payment_method": "CASH", "amount": amount}]})


@pytest.mark.parametrize("components,expected,count", [([{"payment_method": "CASH", "amount": "300"}], Decimal("300"), 1), ([{"payment_method": "CASH", "amount": "150"}, {"payment_method": "QR", "amount": "100"}], Decimal("250"), 2)])
def test_concurrent_payments_do_not_overpay(commercial, token_factory, components, expected, count):
    app, headers, order, _ = setup_order(commercial, token_factory)
    calls = [("post", f"/api/orders/{order['id']}/payments", {"payments": components})] * 2
    responses = together(app, headers, calls)
    assert sorted(status for status, _ in responses) == [201, 422], responses
    rows = Payment.objects.filter(order_id=order["id"])
    assert rows.count() == count and sum(row.amount for row in rows) == expected
    assert Order.objects.get(pk=order["id"]).status == "CONFIRMED"


def test_concurrent_manufacturing_start_consumes_once(commercial, token_factory):
    app, headers, order, _ = setup_order(commercial, token_factory, custom=True)
    assert pay(app, headers, order["id"], "200").status_code == 201
    data = {"consumptions": [{"order_item_id": order["items"][0]["id"], "quantity": 2}], "manufacturing_cost": "50"}
    responses = together(app, headers, [("post", f"/api/orders/{order['id']}/manufacturing/start", data)] * 2)
    assert sorted(status for status, _ in responses) == [200, 409], responses
    exits = InventoryMovement.objects.filter(order_item__order_id=order["id"], movement_type="EXIT")
    assert exits.count() == 1 and exits.get().quantity == 2
    stock = exits.get().inventory
    assert stock.available_quantity == 1 and stock.reserved_quantity == 2


def test_concurrent_deliveries_exit_once(commercial, token_factory):
    app, headers, order, _ = setup_order(commercial, token_factory)
    assert pay(app, headers, order["id"], "400").status_code == 201
    responses = together(app, headers, [("post", f"/api/orders/{order['id']}/deliver", {})] * 2)
    assert sorted(status for status, _ in responses) == [200, 409], responses
    exits = InventoryMovement.objects.filter(order_item__order_id=order["id"], movement_type="EXIT")
    assert exits.count() == 1 and exits.get().quantity == 4
    stock = exits.get().inventory
    assert stock.available_quantity == 1 and stock.reserved_quantity == 0
    assert Order.objects.get(pk=order["id"]).delivered_at is not None


def test_payment_and_edit_share_order_lock(commercial, token_factory):
    app, headers, order, data = setup_order(commercial, token_factory)
    assert pay(app, headers, order["id"], "100").status_code == 201
    edit = {**data, "items": [{"id": order["items"][0]["id"], "product_id": data["items"][0]["product_id"], "quantity": 2}]}
    responses = together(app, headers, [("post", f"/api/orders/{order['id']}/payments", {"payments": [{"payment_method": "QR", "amount": "250"}]}), ("put", f"/api/orders/{order['id']}", edit)])
    assert sorted(status for status, _ in responses) in ([200, 422], [201, 422]), responses
    item = OrderItem.objects.get(order_id=order["id"])
    paid = sum(row.amount for row in Payment.objects.filter(order_id=order["id"]))
    assert paid <= item.quantity * item.unit_price
    stock = Inventory.objects.get(product_id=item.product_id, branch_id=data["branch_id"])
    assert stock.reserved_quantity == item.quantity and stock.available_quantity + stock.reserved_quantity == 5
