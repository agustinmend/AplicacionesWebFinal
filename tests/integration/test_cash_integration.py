import json
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier
from unittest.mock import patch

import pytest
from django.db import connections
from django.test import Client, override_settings
from django.utils import timezone

from core.models import CashClosing, CashExpense, Payment
from core.repositories import cash as repository
from core.services.cash import BUSINESS_ZONE
from test_orders_concurrency import commercial
from test_support.auth import AUDIENCE, DOMAIN, ROLES_CLAIM

pytestmark = pytest.mark.django_db(transaction=True)


def context(commercial, token_factory):
    app, _, data, _ = commercial
    token = token_factory(permissions=["create:orders", "read:orders", "create:payments", "cancel:orders", "create:refunds", "read:cash", "create:cash-expenses", "create:cash-closings"])
    headers = {"Authorization": "Bearer " + token}
    created = app.test_client().post("/api/orders", headers=headers, json=data)
    assert created.status_code == 201, created.json
    day = timezone.localdate(timezone=BUSINESS_ZONE).isoformat()
    return app, headers, {"HTTP_AUTHORIZATION": "Bearer " + token}, created.json, {"branch_id": data["branch_id"], "closing_date": day, "opening_amount": "200", "counted_amount": "200"}


def django_post(path, body, headers):
    return Client().post("/api/cash/" + path, json.dumps(body), content_type="application/json", **headers)


def pay(app, order, headers, cash, qr):
    return app.test_client().post(f"/api/orders/{order['id']}/payments", headers=headers,
        json={"payments": [{"payment_method": "CASH", "amount": cash}, {"payment_method": "QR", "amount": qr}]})


@override_settings(AUTH0_DOMAIN=DOMAIN, AUTH0_AUDIENCE=AUDIENCE, AUTH0_ROLES_CLAIM=ROLES_CLAIM)
def test_flask_transactions_feed_django_cash_and_historical_closing(commercial, token_factory):
    app, flask_headers, headers, order, closing_data = context(commercial, token_factory)
    assert pay(app, order, flask_headers, "100", "100").status_code == 201
    query = {"branch_id": closing_data["branch_id"], "date": closing_data["closing_date"], "opening_amount": "200", "counted_amount": "220"}
    summary = Client().get("/api/cash/summary", query, **headers)
    assert summary.status_code == 200 and summary.json()["cash_income"] == summary.json()["qr_income"] == "100.00", summary.json()
    expense = django_post("expenses", {"branch_id": closing_data["branch_id"], "amount": "30", "description": "Transporte"}, headers)
    assert expense.status_code == 201, expense.json()
    assert app.test_client().post(f"/api/orders/{order['id']}/cancel", headers=flask_headers, json={}).status_code == 200
    for method, amount in [("CASH", "40"), ("QR", "20")]:
        assert app.test_client().post(f"/api/orders/{order['id']}/refunds", headers=flask_headers, json={"payment_method": method, "amount": amount}).status_code == 201
    result = Client().get("/api/cash/summary", query, **headers).json()
    assert result["expected_cash"] == "230.00" and result["difference"] == "-10.00" and result["net_qr"] == "80.00"
    assert result["cash_expenses"] == "30.00" and result["cash_refunds"] == "40.00" and result["qr_refunds"] == "20.00"
    closed = django_post("closings", {**closing_data, "counted_amount": "220", "observations": "Faltante revisado"}, headers)
    assert closed.status_code == 201, closed.json()
    historical = CashClosing.objects.get(pk=closed.json()["id"])
    assert historical.cash_income == historical.qr_income == Decimal("100")
    assert historical.cash_refunds == Decimal("40") and historical.qr_refunds == Decimal("20")
    assert CashExpense.objects.count() == 1 and Payment.objects.filter(order_id=order["id"]).count() == 4
    another = app.test_client().post("/api/orders", headers=flask_headers, json=commercial[2])
    assert another.status_code == 201
    paid = app.test_client().post(f"/api/orders/{another.json['id']}/payments", headers=flask_headers, json={"payments": [{"payment_method": "CASH", "amount": "50"}]})
    assert paid.status_code == 201
    changed = Client().get("/api/cash/summary", query, **headers).json()
    assert changed["movements_changed"] and changed["cash_income"] == "150.00" and changed["closing"]["cash_income"] == "100.00"
    historical.refresh_from_db()
    assert historical.cash_income == Decimal("100")
    assert django_post("expenses", {"branch_id": closing_data["branch_id"], "amount": "10", "description": "Egreso posterior"}, headers).status_code == 201


@override_settings(AUTH0_DOMAIN=DOMAIN, AUTH0_AUDIENCE=AUDIENCE, AUTH0_ROLES_CLAIM=ROLES_CLAIM)
def test_concurrent_closings_create_one_snapshot(commercial, token_factory):
    _, _, headers, _, data = context(commercial, token_factory)
    barrier = Barrier(2)
    original = repository.add_closing
    def add_together(*args, **kwargs):
        barrier.wait(timeout=10)
        return original(*args, **kwargs)
    def request(_):
        try:
            response = django_post("closings", data, headers)
            return response.status_code, response.json()
        finally:
            connections.close_all()
    with patch.object(repository, "add_closing", side_effect=add_together), ThreadPoolExecutor(max_workers=2) as pool:
        responses = list(pool.map(request, range(2)))
    assert sorted(status for status, _ in responses) == [201, 409], responses
    assert CashClosing.objects.filter(branch_id=data["branch_id"]).count() == 1


@override_settings(AUTH0_DOMAIN=DOMAIN, AUTH0_AUDIENCE=AUDIENCE, AUTH0_ROLES_CLAIM=ROLES_CLAIM)
def test_payment_between_snapshot_and_insert_does_not_mix_totals_or_block_flask(commercial, token_factory):
    app, flask_headers, headers, order, data = context(commercial, token_factory)
    original = repository.daily_totals
    def totals_then_payment(*args, **kwargs):
        totals = original(*args, **kwargs)
        def payment():
            try:
                return pay(app, order, flask_headers, "100", "100")
            finally:
                connections.close_all()
        with ThreadPoolExecutor(max_workers=1) as pool:
            received = pool.submit(payment).result(timeout=10)
        assert received.status_code == 201, received.json
        return totals
    with patch.object(repository, "daily_totals", side_effect=totals_then_payment):
        closed = django_post("closings", data, headers)
    assert closed.status_code == 201, closed.json()
    assert closed.json()["cash_income"] == closed.json()["qr_income"] == "0.00"
    current = Client().get(f"/api/cash/closings/{closed.json()['id']}", **headers).json()
    assert current["movements_changed"]
    assert current["current_summary"]["cash_income"] == current["current_summary"]["qr_income"] == "100.00"
