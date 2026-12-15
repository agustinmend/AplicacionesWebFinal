from decimal import Decimal
from unittest.mock import patch

import pytest
from sqlalchemy import event, insert, select, update

from app.extensions import db
from app.models.commercial_policy import CommercialPolicy
from app.models.order import Order, ORDER_STATUSES
from app.models.payment import Payment
from app.repositories import payments as payment_repository
from test_orders import body, create, edit_data, headers, orders


@pytest.fixture
def payment_headers(token_factory):
    return {"Authorization": "Bearer " + token_factory(permissions=["read:orders", "read:payments", "create:payments"])}


def pay(client, order_id, headers, *components):
    return client.post(f"/api/orders/{order_id}/payments", headers=headers, json={"payments": [{"payment_method": method, "amount": amount} for method, amount in components]})


@pytest.mark.parametrize("amount,status", [("199.99", "REGISTERED"), ("200", "CONFIRMED"), ("201", "CONFIRMED"), ("400", "CONFIRMED")])
def test_rn04_deposit_and_no_automatic_manufacturing(orders, headers, payment_headers, amount, status):
    client, connection, ids = orders
    created = create(orders, headers)
    connection.execute(update(CommercialPolicy).values(minimum_deposit_percentage=90))
    response = pay(client, created["id"], payment_headers, ("CASH", amount))
    assert response.status_code == 201, response.json
    order = response.json["order"]
    assert order["status"] == status and order["minimum_deposit"] == "200.00"
    assert Decimal(order["pending_amount"]) == Decimal("400") - Decimal(amount)
    assert order["paid_amount"] == format(Decimal(amount), ".2f")
    assert len(response.json["payments"]) == 1 and response.json["payments"][0]["transaction_type"] == "PAYMENT"


def test_mixed_and_multiple_payments_and_private_history(orders, headers, payment_headers):
    client, connection, ids = orders
    created = create(orders, headers)
    first = pay(client, created["id"], payment_headers, ("CASH", "100"), ("QR", "100"))
    assert first.status_code == 201 and first.json["order"]["status"] == "CONFIRMED"
    second = pay(client, created["id"], payment_headers, ("QR", "200"))
    assert second.status_code == 201 and second.json["order"]["pending_amount"] == "0.00"
    history = client.get(f"/api/orders/{created['id']}/payments?limit=2", headers=payment_headers)
    assert history.status_code == 200 and len(history.json["items"]) == 2
    assert history.json["pagination"] == {"page": 1, "limit": 2, "total": 3, "total_pages": 2}
    assert history.json["order"]["paid_percentage"] == "100.00"
    assert client.get(f"/api/orders/{created['id']}/payments", headers=headers).status_code == 403
    read_order = client.get(f"/api/orders/{created['id']}", headers=headers).json
    assert read_order["paid_amount"] == "400.00" and "payments" not in read_order
    assert "manufacturing_cost" not in history.json["order"]
    assert all(set(row) == {"id", "order_id", "transaction_type", "payment_method", "amount", "created_at"} for row in history.json["items"])


@pytest.mark.parametrize("components", [[("CASH", "0")], [("CASH", "-1")], [("CASH", "NaN")], [("QR", "Infinity")], [("QR", True)], [("QR", "abc")], [("OTHER", "10")], [("CASH", "100"), ("QR", "invalid")], [("CASH", "401")], [("CASH", "300"), ("QR", "101")]])
def test_invalid_and_overpayments_do_not_persist(orders, headers, payment_headers, components):
    created = create(orders, headers)
    response = pay(orders[0], created["id"], payment_headers, *components)
    assert response.status_code in (400, 422), response.json
    assert orders[1].execute(select(Payment.id)).all() == []
    assert orders[0].get(f"/api/orders/{created['id']}", headers=headers).json == created


@pytest.mark.parametrize("data", [{}, {"payments": []}, {"payments": {}}, {"payments": [None]}, {"payments": [{"payment_method": "CASH", "amount": "1", "transaction_type": "REFUND"}]}, {"payments": [{"payment_method": "CASH", "amount": "1", "created_at": "2026-12-15"}]}, {"payments": [{"payment_method": "CASH", "amount": "1"}], "status": "CONFIRMED"}, {"payments": [{"payment_method": "CASH", "amount": "1", "receipt": "forbidden"}]}])
def test_only_approved_fields_and_payment_type(orders, headers, payment_headers, data):
    created = create(orders, headers)
    response = orders[0].post(f"/api/orders/{created['id']}/payments", headers=payment_headers, json=data)
    assert response.status_code == 400


@pytest.mark.parametrize("status", ORDER_STATUSES)
def test_payable_states(orders, headers, payment_headers, status):
    created = create(orders, headers)
    orders[1].execute(update(Order).where(Order.id == created["id"]).values(status=status))
    response = pay(orders[0], created["id"], payment_headers, ("QR", "100"))
    assert response.status_code == (201 if status in ("REGISTERED", "CONFIRMED", "IN_MANUFACTURING", "READY") else 409)
    if status in ("IN_MANUFACTURING", "READY"):
        assert response.json["order"]["status"] == status


def test_zero_order_confirmed_without_fake_payment(orders, headers):
    orders[1].execute(update(CommercialPolicy).values(receptionist_max_discount=400))
    created = create(orders, headers, discount={"mode": "NEGOTIATED", "amount": "400", "reason": "Beneficio autorizado"})
    assert created["total"] == created["minimum_deposit"] == "0.00" and created["status"] == "CONFIRMED"
    assert created["paid_percentage"] == "100.00" and orders[1].execute(select(Payment.id)).all() == []


def test_edit_with_payments_recomputes_state_and_rejects_total_below_net_paid(orders, headers, payment_headers):
    client, connection, ids = orders
    created = create(orders, headers)
    assert pay(client, created["id"], payment_headers, ("CASH", "200")).status_code == 201
    data = edit_data(created)
    data["items"][0]["quantity"] = 3
    response = client.put(f"/api/orders/{created['id']}", headers=headers, json=data)
    assert response.status_code == 200 and response.json["status"] == "REGISTERED", response.json
    assert response.json["pending_amount"] == "400.00" and response.json["minimum_deposit"] == "300.00"
    data["items"][0]["quantity"] = 2
    response = client.put(f"/api/orders/{created['id']}", headers=headers, json=data)
    assert response.status_code == 200 and response.json["status"] == "CONFIRMED"
    before = response.json
    data["discount"] = {"mode": "NEGOTIATED", "amount": "1", "reason": "Acuerdo"}
    data["items"][0]["quantity"] = 1
    assert client.put(f"/api/orders/{created['id']}", headers=headers, json=data).status_code == 422
    assert client.get(f"/api/orders/{created['id']}", headers=headers).json == before
    assert len(connection.execute(select(Payment.id)).all()) == 1


def test_refund_aggregation_is_prepared_without_refund_endpoint(orders, headers, payment_headers):
    client, connection, ids = orders
    created = create(orders, headers)
    pay(client, created["id"], payment_headers, ("CASH", "300"))
    connection.execute(insert(Payment).values(order_id=created["id"], transaction_type="REFUND", payment_method="CASH", amount=Decimal("50")))
    result = client.get(f"/api/orders/{created['id']}", headers=headers).json
    assert result["paid_amount"] == "300.00" and result["refunded_amount"] == "50.00"
    assert result["net_paid_amount"] == "250.00" and result["pending_amount"] == "150.00"
    assert result["paid_percentage"] == "62.50"


def test_failure_after_first_payment_rolls_back_all_and_state(orders, headers, payment_headers):
    created = create(orders, headers)
    original = payment_repository.add_payment
    def fail(*args, **kwargs):
        original(*args, **kwargs)
        db.session.flush()
        raise RuntimeError("Fallo controlado después de insertar")
    with patch.object(payment_repository, "add_payment", side_effect=fail):
        assert pay(orders[0], created["id"], payment_headers, ("CASH", "100"), ("QR", "100")).status_code == 500
    assert orders[1].execute(select(Payment.id)).all() == []
    assert orders[0].get(f"/api/orders/{created['id']}", headers=headers).json == created


def test_permissions_and_no_update_or_delete(orders, headers, payment_headers, token_factory):
    client, connection, ids = orders
    created = create(orders, headers)
    path = f"/api/orders/{created['id']}/payments"
    for method in [client.get, client.post]:
        assert method(path).status_code == 401
        assert method(path, headers=headers).status_code == 403
        customer = {"Authorization": "Bearer " + token_factory(permissions=[])}
        assert method(path, headers=customer).status_code == 403
    assert client.put(path, headers=payment_headers).status_code == client.delete(path, headers=payment_headers).status_code == 405
    assert pay(client, 9223372036854775807, payment_headers, ("CASH", "1")).status_code == 404


def test_list_aggregates_payments_once_for_page(orders, headers, payment_headers):
    client, connection, ids = orders
    for _ in range(3):
        created = create(orders, headers)
        pay(client, created["id"], payment_headers, ("CASH", "20"))
    statements = []
    def capture(connection, cursor, statement, parameters, context, executemany):
        statements.append(statement)
    event.listen(connection, "before_cursor_execute", capture)
    try:
        result = client.get("/api/orders", headers=headers)
    finally:
        event.remove(connection, "before_cursor_execute", capture)
    assert result.status_code == 200 and len(result.json["items"]) == 3
    assert all(order["paid_amount"] == "20.00" for order in result.json["items"])
    assert len([sql for sql in statements if sql.lstrip().startswith("SELECT")]) == 4
