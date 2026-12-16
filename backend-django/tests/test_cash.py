import json
from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal
from unittest.mock import patch

import pytest
from django.db import IntegrityError, connection, transaction
from django.test import override_settings
from django.test.utils import CaptureQueriesContext

from core.models import Branch, CashClosing, CashExpense, Customer, Order, Payment, User
from core.repositories import cash as repository
from core.services.cash import BUSINESS_ZONE, calculate_balance, day_bounds
from test_support.auth import AUDIENCE, DOMAIN, ROLES_CLAIM

pytestmark = pytest.mark.django_db
DAY = date(2026, 12, 15)


def at(day=DAY, hour=12):
    return datetime.combine(day, time(hour), BUSINESS_ZONE).astimezone(timezone.utc)


@pytest.fixture
def cash(client, auth_jwks, token_factory, claims):
    user = User.objects.create(auth0_sub=claims["sub"], full_name="Responsable de caja")
    branch = Branch.objects.create(name="Caja central", address="Prueba")
    other = Branch.objects.create(name="Otra caja", address="Prueba")
    customer = Customer.objects.create(full_name="Cliente de caja", phone="70012345")
    order = Order.objects.create(customer=customer, branch=branch, created_by=user, order_type="DIRECT", origin="IN_STORE", status="CANCELLED", minimum_deposit_percentage=50, manufacturing_cost=999, created_at=at(DAY - timedelta(days=1)))
    header = {"HTTP_AUTHORIZATION": "Bearer " + token_factory(permissions=["read:cash", "create:cash-expenses", "create:cash-closings"])}
    with override_settings(AUTH0_DOMAIN=DOMAIN, AUTH0_AUDIENCE=AUDIENCE, AUTH0_ROLES_CLAIM=ROLES_CLAIM):
        yield client, header, branch, other, user, order


def post(cash, path, data):
    return cash[0].post("/api/cash/" + path, json.dumps(data), content_type="application/json", **cash[1])


def seed(cash):
    _, _, branch, _, user, order = cash
    for kind, method, amount in [("PAYMENT", "CASH", 1500), ("PAYMENT", "QR", 800), ("REFUND", "CASH", 150), ("REFUND", "QR", 50)]:
        Payment.objects.create(order=order, transaction_type=kind, payment_method=method, amount=Decimal(amount), created_at=at())
    CashExpense.objects.create(branch=branch, amount=Decimal("100"), description="Limpieza", created_by=user, created_at=at())


def summary(cash, **values):
    return cash[0].get("/api/cash/summary", {"branch_id": cash[2].pk, "date": DAY.isoformat(), "opening_amount": "200", **values}, **cash[1])


def close(cash, **values):
    return post(cash, "closings", {"branch_id": cash[2].pk, "closing_date": DAY.isoformat(), "opening_amount": "200", "counted_amount": "1450", **values})


@pytest.mark.parametrize("opening,income,expenses,refunds,counted,expected", [("200", "1500", "100", "150", "1450", "0.00"),
    ("200", "1500", "100", "150", "1430", "-20.00"), ("200", "1500", "100", "150", "1470", "20.00"),
    ("100", "0", "0", "0", "100", "0.00"), ("0", "500", "100", "50", "350", "0.00")])
def test_rn17_formula(opening, income, expenses, refunds, counted, expected):
    values = {"cash_income": Decimal(income), "cash_expenses": Decimal(expenses), "cash_refunds": Decimal(refunds), "qr_income": Decimal("800"), "qr_refunds": Decimal("50")}
    result = calculate_balance(values, Decimal(opening), Decimal(counted))
    assert str(result["difference"]) == expected and result["net_qr"] == Decimal("750")
    assert result["expected_cash"] == Decimal(opening) + result["net_cash"]


def test_summary_reads_transactions_once_independent_of_order_date_or_status(cash):
    seed(cash)
    response = summary(cash, counted_amount="1430")
    assert response.status_code == 200, response.json()
    data = response.json()
    for field, expected in {"cash_income": "1500.00", "qr_income": "800.00", "cash_expenses": "100.00", "cash_refunds": "150.00", "qr_refunds": "50.00", "expected_cash": "1450.00", "difference": "-20.00", "net_qr": "750.00"}.items():
        assert data[field] == expected
    assert data["closing"] is None and not data["movements_changed"]
    assert CashClosing.objects.count() == 0
    assert "manufacturing_cost" not in data and "right_sphere" not in str(data)
    assert summary(cash).json()["difference"] is None


def test_daily_aggregates_share_one_sql_statement(cash):
    seed(cash)
    with CaptureQueriesContext(connection) as queries:
        totals = repository.daily_totals(cash[2].pk, *day_bounds(DAY))
    assert len(queries) == 1 and queries[0]["sql"].upper().count("SUM(") == 5
    assert totals["cash_income"] == Decimal("1500") and totals["cash_expense_total"] == Decimal("100")


def test_branch_dates_and_midnight_are_independent(cash):
    seed(cash)
    order, user, other = cash[5], cash[4], cash[3]
    other_order = Order.objects.create(customer=order.customer, branch=other, created_by=user, order_type="DIRECT", origin="IN_STORE", status="REGISTERED", minimum_deposit_percentage=50)
    Payment.objects.create(order=other_order, transaction_type="PAYMENT", payment_method="CASH", amount=999, created_at=at())
    for instant, amount in [(at(DAY, 0) - timedelta(microseconds=1), 100), (at(DAY, 0), 20), (at(DAY + timedelta(days=1), 0) - timedelta(microseconds=1), 30), (at(DAY + timedelta(days=1), 0), 200)]:
        Payment.objects.create(order=order, transaction_type="PAYMENT", payment_method="CASH", amount=amount, created_at=instant)
    assert summary(cash).json()["cash_income"] == "1550.00"
    assert summary(cash, branch_id=other.pk).json()["cash_income"] == "999.00"
    assert summary(cash, date=(DAY - timedelta(days=1)).isoformat()).json()["cash_income"] == "100.00"


def test_register_expense_uses_identity_date_and_updates_summary(cash):
    result = post(cash, "expenses", {"branch_id": cash[2].pk, "amount": "10.125", "description": "  Transporte  "})
    assert result.status_code == 201, result.json()
    expense = CashExpense.objects.get(pk=result.json()["id"])
    assert expense.amount == Decimal("10.13") and expense.description == "Transporte"
    assert expense.created_by_id == cash[4].pk and expense.created_at.tzinfo is not None
    response = summary(cash, date=expense.created_at.astimezone(BUSINESS_ZONE).date().isoformat())
    assert response.json()["cash_expenses"] == "10.13"


@pytest.mark.parametrize("field,value", [("amount", "0"), ("amount", "-1"), ("amount", "NaN"), ("amount", "Infinity"), ("amount", True), ("amount", "10000000000"), ("description", " "), ("description", None), ("branch_id", 9223372036854775807), ("created_by_id", 1), ("created_at", "2000-01-01"), ("payment_method", "QR")])
def test_invalid_expenses(cash, field, value):
    response = post(cash, "expenses", {"branch_id": cash[2].pk, "amount": "10", "description": "Concepto", field: value})
    assert response.status_code == (404 if field == "branch_id" else 400), response.json()
    assert CashExpense.objects.count() == 0


@pytest.mark.parametrize("counted,difference", [("1430", "-20.00"), ("1450", "0.00"), ("1470", "20.00")])
def test_closing_stores_history_with_any_difference(cash, counted, difference):
    seed(cash)
    before = list(Payment.objects.values())
    result = close(cash, counted_amount=counted, observations="Diferencia revisada")
    assert result.status_code == 201, result.json()
    data = result.json()
    assert data["expected_cash"] == "1450.00" and data["difference"] == difference and data["closed_by_id"] == cash[4].pk
    assert data["observations"] == "Diferencia revisada"
    assert list(Payment.objects.values()) == before and CashExpense.objects.count() == 1
    assert close(cash).status_code == 409 and CashClosing.objects.count() == 1
    assert close(cash, branch_id=cash[3].pk, opening_amount="0", counted_amount="0").status_code == 201


def test_empty_day_negative_expected_and_no_automatic_adjustments(cash):
    empty = close(cash, opening_amount="100", counted_amount="100")
    assert empty.status_code == 201 and empty.json()["difference"] == "0.00"
    CashExpense.objects.create(branch=cash[3], amount=300, description="Salida", created_by=cash[4], created_at=at())
    negative = close(cash, branch_id=cash[3].pk, opening_amount="0", counted_amount="0")
    assert negative.status_code == 201 and negative.json()["expected_cash"] == "-300.00" and negative.json()["difference"] == "300.00"
    assert Payment.objects.count() == 0 and CashExpense.objects.count() == 1


@pytest.mark.parametrize("field,value", [("closing_date", "2999-01-01"), ("closing_date", "2026-02-30"), ("opening_amount", "-1"), ("counted_amount", "-1"), ("counted_amount", "NaN"), ("observations", []), ("cash_income", "1"), ("expected_cash", "1"), ("difference", "0"), ("closed_by_id", 1), ("created_at", "2000-01-01"), ("branch_id", 9223372036854775807)])
def test_invalid_closing_inputs(cash, field, value):
    response = close(cash, **{field: value})
    assert response.status_code == (404 if field == "branch_id" else 400), response.json()
    assert CashClosing.objects.count() == 0


def test_later_movements_leave_history_and_warn(cash):
    seed(cash)
    result = close(cash)
    assert result.status_code == 201
    closing = CashClosing.objects.get(pk=result.json()["id"])
    original = {field: getattr(closing, field) for field in ("cash_income", "cash_expenses", "cash_refunds", "qr_income", "qr_refunds", "counted_amount", "created_at")}
    Payment.objects.create(order=cash[5], transaction_type="PAYMENT", payment_method="CASH", amount=40, created_at=at())
    CashExpense.objects.create(branch=cash[2], amount=10, description="Posterior", created_by=cash[4], created_at=at())
    current = summary(cash).json()
    assert current["movements_changed"] and current["cash_income"] == "1540.00"
    assert current["closing"]["cash_income"] == "1500.00"
    detail = cash[0].get(f"/api/cash/closings/{closing.id}", **cash[1]).json()
    assert detail["movements_changed"] and detail["current_summary"]["expected_cash"] == "1480.00"
    assert detail["expected_cash"] == "1450.00"
    closing.refresh_from_db()
    assert original == {field: getattr(closing, field) for field in original}
    assert cash[0].put(f"/api/cash/closings/{closing.pk}", "{}", content_type="application/json", **cash[1]).status_code == 405
    assert cash[0].delete(f"/api/cash/closings/{closing.pk}", **cash[1]).status_code == 405


def test_union_movements_filters_search_sort_and_pagination(cash):
    seed(cash)
    params = {"branch_id": cash[2].pk, "starts_on": DAY.isoformat(), "ends_on": DAY.isoformat(), "limit": 2, "sort_by": "amount", "sort_order": "asc"}
    result = cash[0].get("/api/cash/movements", params, **cash[1])
    assert result.status_code == 200, result.json()
    assert result.json()["pagination"] == {"page": 1, "limit": 2, "total": 5, "total_pages": 3}
    assert [row["amount"] for row in result.json()["items"]] == ["50.00", "100.00"]
    assert all(set(row) == {"id", "movement_type", "created_at", "amount", "branch_id", "branch_name", "order_id", "description"} for row in result.json()["items"])
    assert {row["id"] for row in result.json()["branches"]} >= {cash[2].pk, cash[3].pk}
    expenses = cash[0].get("/api/cash/movements", {**params, "search": "Limpieza"}, **cash[1]).json()
    assert expenses["pagination"]["total"] == 1 and expenses["items"][0]["movement_type"] == "CASH_EXPENSE"
    for kind in ("CASH_PAYMENT", "QR_PAYMENT", "CASH_REFUND", "QR_REFUND", "CASH_EXPENSE"):
        filtered = cash[0].get("/api/cash/movements", {**params, "movement_type": kind}, **cash[1]).json()
        assert filtered["pagination"]["total"] == 1 and filtered["items"][0]["movement_type"] == kind


def test_expenses_and_closings_are_paged_without_n_plus_one(cash):
    seed(cash)
    close(cash, counted_amount="1430", observations="Faltante")
    close(cash, branch_id=cash[3].pk, opening_amount="0", counted_amount="0")
    response = cash[0].get("/api/cash/closings", {"has_difference": "true", "sort_by": "difference", "sort_order": "asc"}, **cash[1])
    assert response.status_code == 200 and response.json()["pagination"]["total"] == 1
    assert response.json()["items"][0]["difference"] == "-20.00"
    with CaptureQueriesContext(connection) as queries:
        response = cash[0].get("/api/cash/expenses", **cash[1])
    assert response.status_code == 200 and len(queries) == 2
    assert response.json()["items"][0]["created_by_name"] == "Responsable de caja"


@pytest.mark.parametrize("path,method,body,permission", [("movements", "get", None, "read:cash"), ("expenses", "get", None, "read:cash"),
    ("expenses", "post", {}, "create:cash-expenses"), ("summary", "get", None, "read:cash"), ("closings", "get", None, "read:cash"),
    ("closings/1", "get", None, "read:cash"), ("closings", "post", {}, "create:cash-closings")])
def test_authentication_and_specific_permissions(cash, token_factory, path, method, body, permission):
    client = cash[0]
    kwargs = {"data": json.dumps(body), "content_type": "application/json"} if method == "post" else {}
    assert getattr(client, method)("/api/cash/" + path, **kwargs).status_code == 401
    for scopes in ([], ["read:orders", "create:payments"], ["read:prescriptions"]):
        limited = {"HTTP_AUTHORIZATION": "Bearer " + token_factory(permissions=scopes)}
        assert getattr(client, method)("/api/cash/" + path, **kwargs, **limited).status_code == 403
    allowed = {"HTTP_AUTHORIZATION": "Bearer " + token_factory(permissions=[permission])}
    assert getattr(client, method)("/api/cash/" + path, **kwargs, **allowed).status_code not in (401, 403)


@pytest.mark.parametrize("path,params", [("movements", {"limit": 101}), ("expenses", {"sort_by": "amount;DROP"}),
    ("closings", {"has_difference": "yes"}), ("movements", {"movement_type": "OTHER"}), ("movements", {"starts_on": "bad"}),
    ("expenses", {"starts_on": "2026-12-15", "ends_on": "2026-12-14"}), ("movements", {"page": "0"})])
def test_invalid_filters(cash, path, params):
    assert cash[0].get("/api/cash/" + path, params, **cash[1]).status_code == 400


def test_only_approved_fields_schema_constraints_and_immutability(cash):
    assert {field.column for field in CashExpense._meta.fields} == {"id", "branch_id", "amount", "description", "created_by_id", "created_at"}
    assert {field.column for field in CashClosing._meta.fields} == {"id", "branch_id", "closing_date", "opening_amount", "cash_income", "cash_expenses", "cash_refunds", "qr_income", "qr_refunds", "counted_amount", "observations", "closed_by_id", "created_at"}
    seed(cash)
    closing = close(cash).json()
    with pytest.raises(IntegrityError), transaction.atomic():
        CashExpense.objects.create(branch=cash[2], amount=0, description="Inválido", created_by=cash[4])
    values = CashClosing.objects.values().get(pk=closing["id"])
    values.pop("id")
    with pytest.raises(IntegrityError), transaction.atomic():
        CashClosing.objects.create(**values)
    assert cash[0].delete("/api/cash/expenses", **cash[1]).status_code == 405


def test_closing_rolls_back_after_insert(cash):
    seed(cash)
    original = repository.add_closing
    def fail(*args, **kwargs):
        original(*args, **kwargs)
        raise RuntimeError("Fallo posterior al cierre")
    with patch.object(repository, "add_closing", side_effect=fail):
        response = close(cash)
    assert response.status_code == 500 and CashClosing.objects.count() == 0
    assert Payment.objects.count() == 4 and CashExpense.objects.count() == 1
