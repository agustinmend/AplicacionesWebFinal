from datetime import date, datetime, time, timedelta, timezone
from decimal import Decimal

import pytest
from django.db import connection
from django.test import override_settings
from django.test.utils import CaptureQueriesContext

from core.models import Branch, CashClosing, CashExpense, Customer, Inventory, InventoryMovement, Order, OrderItem, Payment, Product, ProductCategory, User
from core.services import reports
from core.services.cash import BUSINESS_ZONE
from test_support.auth import AUDIENCE, DOMAIN, ROLES_CLAIM

pytestmark = pytest.mark.django_db
DAY = date(2026, 12, 15)


def at(day=DAY, hour=12):
    return datetime.combine(day, time(hour), BUSINESS_ZONE).astimezone(timezone.utc)


@pytest.fixture
def data(client, auth_jwks, token_factory, claims):
    user = User.objects.create(auth0_sub=claims["sub"], full_name="Administrador de reportes")
    branch = Branch.objects.create(name="Reportes central", address="Prueba")
    other = Branch.objects.create(name="Reportes otra", address="Prueba")
    category = ProductCategory.objects.create(name="Categoría reportes")
    product = Product.objects.create(category=category, name="Montura reportes", tracks_stock=True, cost=999, sale_price=999)
    missing = Product.objects.create(category=category, name="Producto sin inventario", tracks_stock=True, cost=30, sale_price=40)
    service = Product.objects.create(category=category, name="Servicio sin stock", tracks_stock=False, cost=100, sale_price=200)
    stock = Inventory.objects.create(product=product, branch=branch, available_quantity=5, reserved_quantity=2, defective_quantity=1, minimum_stock=5)
    Inventory.objects.create(product=product, branch=other, available_quantity=100, minimum_stock=3)
    customer = Customer.objects.create(full_name="Cliente reservado", phone="70012345")
    def order(status, **values):
        return Order.objects.create(customer=customer, branch=branch, created_by=user, order_type="CUSTOM", origin="IN_STORE", status=status,
            minimum_deposit_percentage=50, created_at=at(DAY - timedelta(days=10)) if status == "DELIVERED" else at(), **values)
    delivered = order("DELIVERED", delivered_at=at(), discount_amount=50, manufacturing_cost=100)
    first = OrderItem.objects.create(order=delivered, product=product, quantity=2, unit_price=200, unit_cost=100)
    OrderItem.objects.create(order=delivered, product=service, quantity=1, unit_price=600, unit_cost=150)
    OrderItem.objects.create(order=delivered, product=product, quantity=0, unit_price=9999, unit_cost=9999)
    for method, amount in [("CASH", 400), ("QR", 300), ("CASH", 250)]:
        Payment.objects.create(order=delivered, transaction_type="PAYMENT", payment_method=method, amount=amount, created_at=at(DAY - timedelta(days=3)))
    Payment.objects.create(order=delivered, transaction_type="REFUND", payment_method="QR", amount=50, created_at=at())
    negative = order("DELIVERED", delivered_at=at(), manufacturing_cost=50)
    OrderItem.objects.create(order=negative, product=product, quantity=1, unit_price=100, unit_cost=200)
    Payment.objects.create(order=negative, transaction_type="PAYMENT", payment_method="CASH", amount=100, created_at=at())
    cancelled = order("CANCELLED", manufacturing_cost=50)
    cancelled_item = OrderItem.objects.create(order=cancelled, product=product, quantity=2, unit_price=200, unit_cost=100)
    OrderItem.objects.create(order=cancelled, product=service, quantity=1, unit_price=100, unit_cost=50)
    Payment.objects.create(order=cancelled, transaction_type="PAYMENT", payment_method="CASH", amount=300, created_at=at())
    Payment.objects.create(order=cancelled, transaction_type="REFUND", payment_method="CASH", amount=100, created_at=at())
    active = order("IN_MANUFACTURING", manufacturing_cost=200)
    OrderItem.objects.create(order=active, product=product, quantity=2, unit_price=300, unit_cost=300)
    Payment.objects.create(order=active, transaction_type="PAYMENT", payment_method="QR", amount=150, created_at=at())
    for kind, quantity, cost, item, reserved in [("EXIT", 2, 100, first, True), ("EXIT", 1, 80, cancelled_item, True),
        ("RELEASE", 1, 100, cancelled_item, True), ("LOSS", 1, 100, first, True), ("LOSS", 2, 30, None, False), ("DEFECT", 3, 20, None, False)]:
        InventoryMovement.objects.create(inventory=stock, order_item=item, movement_type=kind, quantity=quantity, unit_cost=cost,
            from_reserved=reserved, performed_by=user, created_at=at())
    CashExpense.objects.create(branch=branch, amount=25, description="Concepto de caja", created_by=user, created_at=at())
    headers = {"HTTP_AUTHORIZATION": "Bearer " + token_factory(permissions=["read:profits", "read:inventory-report", "read:financial-report"])}
    with override_settings(AUTH0_DOMAIN=DOMAIN, AUTH0_AUDIENCE=AUDIENCE, AUTH0_ROLES_CLAIM=ROLES_CLAIM):
        yield client, headers, {"branch": branch, "other": other, "user": user, "category": category, "product": product,
            "missing": missing, "service": service, "delivered": delivered, "negative": negative, "cancelled": cancelled, "active": active}


def get(data, path, **params):
    return data[0].get("/api/reports/" + path, {"branch_id": data[2]["branch"].pk, "date_from": DAY.isoformat(), "date_to": DAY.isoformat(), **params}, **data[1])


def test_profit_does_not_multiply_details_payments_or_discounts(data):
    response = get(data, "profits")
    assert response.status_code == 200, response.json()
    delivered = response.json()["delivered"]
    assert delivered["count"] == 2 and delivered["paid_amount"] == "1050.00" and delivered["refunded_amount"] == "50.00"
    assert delivered["net_revenue"] == "1000.00" and delivered["recognized_cost"] == "550.00" and delivered["manufacturing_cost"] == "150.00"
    assert delivered["discount_amount"] == "50.00" and delivered["commercial_total"] == "1050.00"
    assert delivered["result"] == "300.00" and delivered["profit_margin_percentage"] == "30.00"
    detailed = get(data, "profits/details", sort_by="result", sort_order="desc", limit=1)
    assert detailed.status_code == 200, detailed.json()
    first = detailed.json()["items"][0]
    assert first["id"] == data[2]["delivered"].pk and first["result"] == "450.00" and first["profit_margin_percentage"] == "50.00"
    assert first["reference_basis"] == "delivered_at" and detailed.json()["pagination"]["total"] == 2
    assert get(data, "profits", limit=1, page=2).json()["delivered"] == delivered
    Product.objects.filter(pk=data[2]["product"].pk).update(cost=9000, sale_price=9000)
    assert get(data, "profits").json()["delivered"] == delivered


def test_cancelled_results_only_charge_consumed_materials_and_show_refund_potential(data):
    summary = get(data, "profits").json()
    cancelled = summary["cancelled"]
    assert cancelled["net_revenue"] == "200.00" and cancelled["recognized_cost"] == "80.00" and cancelled["result"] == "70.00"
    assert cancelled["maximum_refundable"] == "120.00" and cancelled["potential_refund_count"] == 1
    row = get(data, "profits/details", group="CANCELLED").json()["items"][0]
    assert row["reference_basis"] == "created_at" and row["maximum_refundable"] == "120.00"
    assert summary["active"]["net_revenue"] == "150.00" and "result" not in summary["active"]
    active = get(data, "profits/details", group="ACTIVE").json()["items"][0]
    assert active["result"] is None and active["recognized_cost"] is None
    losses = summary["inventory_losses"]
    assert losses == {"defect_cost": "60.00", "loss_cost": "160.00", "included_in_delivered_cost": "100.00", "not_in_delivered_cost": "120.00"}
    assert summary["cash_expenses"] == "25.00"


@pytest.mark.parametrize("revenue,result,expected", [("100", "-50", "-50.00"), ("0", "-10", None), ("-1", "-50", None), ("3", "1", "33.33")])
def test_margin_and_negative_results(revenue, result, expected):
    value = reports.margin(Decimal(result), Decimal(revenue))
    assert (str(value) if value is not None else None) == expected


def test_reference_dates_are_delivery_registration_and_transaction_dates(data):
    delivered = data[2]["delivered"]
    delivered.delivered_at = at(DAY + timedelta(days=1), 0)
    delivered.save(update_fields=["delivered_at"])
    assert get(data, "profits").json()["delivered"]["count"] == 1
    assert get(data, "profits", date_from=(DAY + timedelta(days=1)).isoformat(), date_to=(DAY + timedelta(days=1)).isoformat()).json()["delivered"]["count"] == 1
    cancelled = data[2]["cancelled"]
    cancelled.created_at = at(DAY - timedelta(days=1), 23)
    cancelled.save(update_fields=["created_at"])
    assert get(data, "profits").json()["cancelled"]["count"] == 0
    assert get(data, "financial").json()["movements"]["cash_refunds"] == "100.00"


def test_inventory_missing_products_threshold_and_values_without_writes(data):
    before = Inventory.objects.count()
    response = get(data, "inventory", category_id=data[2]["category"].pk)
    assert response.status_code == 200, response.json()
    current = response.json()["current"]
    assert current == {"products": 2, "low_stock_products": 2, "unavailable_products": 1, "available_quantity": 5, "reserved_quantity": 2,
        "defective_quantity": 1, "available_value": "4995.00", "reserved_value": "1998.00", "defective_value": "999.00"}
    details = get(data, "inventory/details", sort_by="available_quantity", sort_order="asc", limit=1)
    assert details.status_code == 200, details.json()
    row = details.json()["items"][0]
    assert row["product_id"] == data[2]["missing"].pk and row["missing_branch_count"] == 1 and row["is_low_stock"]
    assert details.json()["pagination"]["total"] == 2
    assert Inventory.objects.count() == before
    assert get(data, "inventory", date_from="2000-01-01", date_to="2000-01-02").json()["current"] == current
    assert get(data, "inventory", date_from="2000-01-01", date_to="2000-01-02").json()["historical"]["loss_quantity"] == 0


def test_inventory_consolidation_keeps_low_branches_and_separates_history(data):
    response = data[0].get("/api/reports/inventory", **data[1])
    assert response.status_code == 200, response.json()
    current = response.json()["current"]
    assert current["available_quantity"] == 105 and current["low_stock_products"] == 2
    history = get(data, "inventory").json()["historical"]
    assert history == {"defect_quantity": 3, "loss_quantity": 3, "defect_cost": "60.00", "loss_cost": "160.00"}
    filtered = get(data, "inventory/movements", movement_type="LOSS", product_id=data[2]["product"].pk, limit=1, sort_by="total_cost")
    assert filtered.status_code == 200, filtered.json()
    assert filtered.json()["pagination"]["total"] == 2 and len(filtered.json()["items"]) == 1
    assert get(data, "inventory/details", stock_condition="NO_STOCK").json()["items"][0]["product_id"] == data[2]["missing"].pk
    assert get(data, "inventory/details", search="Montura").json()["pagination"]["total"] == 1


def test_financial_reuses_cash_formulas_without_opening_or_duplicate_refunds(data):
    response = get(data, "financial")
    assert response.status_code == 200, response.json()
    money = response.json()["movements"]
    assert money == {"cash_income": "400.00", "cash_expenses": "25.00", "cash_refunds": "100.00", "qr_income": "150.00", "qr_refunds": "50.00",
        "net_cash": "275.00", "net_qr": "100.00", "net_income": "400.00", "total_net_flow": "375.00"}
    details = get(data, "financial/details", limit=1)
    assert details.status_code == 200, details.json()
    assert details.json()["pagination"]["total"] == 6
    assert get(data, "financial", page=2, limit=1).json()["movements"] == money


def test_financial_closings_keep_shortages_surpluses_and_historical_detail(data):
    values = {"closing_date": DAY, "opening_amount": 200, "cash_income": 1500, "cash_expenses": 100, "cash_refunds": 150, "qr_income": 800, "qr_refunds": 50, "closed_by": data[2]["user"]}
    first = CashClosing.objects.create(branch=data[2]["branch"], counted_amount=1430, observations="Faltante", **values)
    CashClosing.objects.create(branch=data[2]["other"], counted_amount=1470, observations="Sobrante", **values)
    response = data[0].get("/api/reports/financial", {"date_from": DAY.isoformat(), "date_to": DAY.isoformat()}, **data[1])
    assert response.status_code == 200, response.json()
    assert response.json()["closings"] == {"count": 2, "shortages": 1, "surpluses": 1, "balanced": 0, "shortage_amount": "-20.00", "surplus_amount": "20.00"}
    listed = get(data, "financial/details", view="closings", has_difference="true").json()
    assert listed["pagination"]["total"] == 1 and listed["items"][0]["cash_income"] == "1500.00"
    detail = data[0].get(f"/api/reports/financial/closings/{first.pk}", **data[1])
    assert detail.status_code == 200 and detail.json()["expected_cash"] == "1450.00" and detail.json()["difference"] == "-20.00"
    assert detail.json()["movements_changed"] and detail.json()["closed_by_name"] == "Administrador de reportes"


def test_empty_periods_and_no_private_or_clinical_data(data):
    result = get(data, "profits", date_from="1999-01-01", date_to="1999-01-02").json()
    assert result["delivered"]["count"] == 0 and result["delivered"]["result"] == "0.00" and result["delivered"]["profit_margin_percentage"] is None
    financial = get(data, "financial", branch_id=data[2]["other"].pk).json()
    assert financial["movements"]["total_net_flow"] == "0.00"
    row = get(data, "profits/details").json()["items"][0]
    assert not {"customer_name", "prescription_id", "right_sphere", "auth0_sub", "email"} & set(row)


@pytest.mark.parametrize("path,scope", [("profits", "read:profits"), ("profits/details", "read:profits"),
    ("inventory", "read:inventory-report"), ("inventory/details", "read:inventory-report"), ("inventory/movements", "read:inventory-report"),
    ("financial", "read:financial-report"), ("financial/details", "read:financial-report"), ("financial/closings/1", "read:financial-report")])
def test_report_permissions_are_distinct_from_operational_permissions(data, token_factory, path, scope):
    client = data[0]
    assert client.get("/api/reports/" + path).status_code == 401
    for permissions in ([], ["read:inventory", "read:products", "read:costs"], ["read:orders", "read:payments", "read:cash"], ["read:prescriptions"]):
        assert client.get("/api/reports/" + path, HTTP_AUTHORIZATION="Bearer " + token_factory(permissions=permissions)).status_code == 403
    assert client.get("/api/reports/" + path, HTTP_AUTHORIZATION="Bearer " + token_factory(permissions=[scope])).status_code not in (401, 403)


@pytest.mark.parametrize("path,params", [("profits", {"branch_id": 9223372036854775807}), ("profits", {"date_from": "bad"}),
    ("profits", {"date_from": "2026-12-20", "date_to": "2026-12-15"}), ("profits/details", {"group": "OTHER"}),
    ("profits/details", {"sort_by": "customer_id"}), ("inventory", {"category_id": 9223372036854775807}),
    ("inventory", {"stock_condition": "BAD"}), ("inventory/movements", {"movement_type": "OTHER"}),
    ("inventory/details", {"limit": 101}), ("financial/details", {"view": "BAD"}), ("financial/details", {"page": 0})])
def test_invalid_report_filters(data, path, params):
    response = get(data, path, **params)
    assert response.status_code == (404 if "branch_id" in params or "category_id" in params else 400), response.json()


def test_query_count_does_not_grow_per_result(data):
    with CaptureQueriesContext(connection) as queries:
        response = data[0].get("/api/reports/profits/details", {"limit": 100}, **data[1])
    assert response.status_code == 200 and len(queries) == 2
    with CaptureQueriesContext(connection) as queries:
        response = data[0].get("/api/reports/inventory/movements", {"limit": 100}, **data[1])
    assert response.status_code == 200 and len(queries) == 2


@pytest.mark.parametrize("available,low", [(4, True), (5, True), (6, False)])
def test_low_stock_checks_each_selected_branch_in_postgresql(data, available, low):
    Inventory.objects.filter(product=data[2]["product"], branch=data[2]["branch"]).update(available_quantity=available)
    response = get(data, "inventory/details", product_id=data[2]["product"].pk)
    assert response.status_code == 200, response.json()
    row = response.json()["items"][0]
    assert row["is_low_stock"] is low and row["branch_id"] == data[2]["branch"].pk


def test_refund_potential_is_clamped_per_order_before_aggregation(data):
    original = data[2]["cancelled"]
    order = Order.objects.create(customer=original.customer, branch=original.branch, created_by=original.created_by,
        order_type="CUSTOM", origin="IN_STORE", status="CANCELLED", minimum_deposit_percentage=50, created_at=at())
    item = OrderItem.objects.create(order=order, product=data[2]["product"], quantity=1, unit_cost=100, unit_price=200)
    Payment.objects.create(order=order, transaction_type="PAYMENT", payment_method="CASH", amount=20, created_at=at())
    stock = Inventory.objects.get(product=data[2]["product"], branch=data[2]["branch"])
    InventoryMovement.objects.create(inventory=stock, order_item=item, movement_type="EXIT", from_reserved=True,
        quantity=1, unit_cost=100, performed_by=data[2]["user"], created_at=at())
    cancelled = get(data, "profits").json()["cancelled"]
    assert cancelled["maximum_refundable"] == "120.00" and cancelled["potential_refund_count"] == 1
    assert cancelled["result"] == "-10.00"
