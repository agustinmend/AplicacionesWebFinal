import json
from decimal import Decimal

import pytest
from django.test import Client, override_settings
from django.utils import timezone

from core.models import Product
from core.services.cash import BUSINESS_ZONE
from test_orders_concurrency import commercial
from test_support.auth import AUDIENCE, DOMAIN, ROLES_CLAIM

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.mark.parametrize("scenario", ["direct", "custom", "active", "cancel_before", "cancel_after"])
@override_settings(AUTH0_DOMAIN=DOMAIN, AUTH0_AUDIENCE=AUDIENCE, AUTH0_ROLES_CLAIM=ROLES_CLAIM)
def test_flask_operations_feed_three_django_reports(commercial, token_factory, scenario):
    app, _, base, products = commercial
    custom = scenario in ("custom", "active", "cancel_after")
    if custom:
        Product.objects.filter(pk=products[0].pk).update(requires_manufacturing=True)
    token = token_factory(permissions=["create:orders", "read:orders", "create:payments", "cancel:orders", "create:refunds",
        "manufacture:orders", "deliver:orders", "create:inventory-movements", "create:products", "update:prices", "read:costs",
        "read:profits", "read:inventory-report", "read:financial-report", "create:cash-expenses", "create:cash-closings"])
    headers = {"Authorization": "Bearer " + token}
    django_headers = {"HTTP_AUTHORIZATION": "Bearer " + token}
    client = app.test_client()
    created = client.post("/api/orders", headers=headers, json={**base, "items": [{"product_id": products[0].pk, "quantity": 2}, {"product_id": products[1].pk, "quantity": 1}]})
    assert created.status_code == 201, created.json
    order = created.json
    path = f"/api/orders/{order['id']}"
    components = [{"payment_method": "CASH", "amount": "100"}]
    if scenario != "active":
        components.append({"payment_method": "QR", "amount": "100"})
    assert client.post(path + "/payments", headers=headers, json={"payments": components}).status_code == 201
    if scenario != "active":
        assert client.post(path + "/payments", headers=headers, json={"payments": [{"payment_method": "CASH", "amount": "100"}]}).status_code == 201
    if scenario in ("custom", "cancel_after"):
        started = client.post(path + "/manufacturing/start", headers=headers, json={"manufacturing_cost": "50", "consumptions": [{"order_item_id": order["items"][0]["id"], "quantity": 1}]})
        assert started.status_code == 200, started.json
    if scenario == "custom":
        assert client.post(path + "/manufacturing/complete", headers=headers, json={}).status_code == 200
    if scenario in ("direct", "custom"):
        assert client.post(path + "/deliver", headers=headers, json={}).status_code == 200
    if scenario.startswith("cancel"):
        assert client.post(path + "/cancel", headers=headers, json={}).status_code == 200
        for method, amount in [("CASH", "20"), ("QR", "80")]:
            assert client.post(path + "/refunds", headers=headers, json={"payment_method": method, "amount": amount}).status_code == 201
    for kind, product in [("DEFECT", products[0]), ("LOSS", products[1])]:
        adjusted = client.post("/api/inventory/adjustments", headers=headers, json={"branch_id": base["branch_id"], "product_id": product.pk, "movement_type": kind, "quantity": 1, "reason": "Ajuste real para reporte"})
        assert adjusted.status_code == 201, adjusted.json
    missing = client.post("/api/products", headers=headers, json={"category_id": products[0].category_id, "name": "Producto sin entrada para reporte", "tracks_stock": True, "cost": "30", "sale_price": "40"})
    assert missing.status_code == 201, missing.json
    expense = Client().post("/api/cash/expenses", json.dumps({"branch_id": base["branch_id"], "amount": "20", "description": "Egreso del período"}), content_type="application/json", **django_headers)
    assert expense.status_code == 201, expense.json()
    day = timezone.localdate(timezone=BUSINESS_ZONE).isoformat()
    closing = Client().post("/api/cash/closings", json.dumps({"branch_id": base["branch_id"], "closing_date": day, "opening_amount": "100", "counted_amount": "0", "observations": "Faltante revisado"}), content_type="application/json", **django_headers)
    assert closing.status_code == 201, closing.json()
    params = {"branch_id": base["branch_id"], "date_from": day, "date_to": day}
    profit = Client().get("/api/reports/profits", params, **django_headers)
    assert profit.status_code == 200, profit.json()
    result = profit.json()
    if scenario in ("direct", "custom"):
        assert result["delivered"]["net_revenue"] == "300.00" and result["delivered"]["recognized_cost"] == "30.00"
        assert result["delivered"]["result"] == ("220.00" if custom else "270.00")
    elif scenario.startswith("cancel"):
        assert result["cancelled"]["net_revenue"] == "200.00"
        assert result["cancelled"]["recognized_cost"] == ("10.00" if scenario == "cancel_after" else "0.00")
        assert result["cancelled"]["result"] == ("140.00" if scenario == "cancel_after" else "200.00")
    else:
        assert result["active"]["net_revenue"] == "100.00" and result["delivered"]["result"] == "0.00"
    assert result["inventory_losses"]["defect_cost"] == result["inventory_losses"]["loss_cost"] == "10.00"
    assert result["cash_expenses"] == "20.00"
    Product.objects.filter(pk__in=[product.pk for product in products]).update(cost=999, sale_price=9999)
    assert Client().get("/api/reports/profits", params, **django_headers).json() == result
    inventory = Client().get("/api/reports/inventory", params, **django_headers)
    assert inventory.status_code == 200, inventory.json()
    assert inventory.json()["current"]["unavailable_products"] >= 1
    assert inventory.json()["historical"]["defect_cost"] == inventory.json()["historical"]["loss_cost"] == "10.00"
    unavailable = Client().get("/api/reports/inventory/details", {**params, "product_id": missing.json["id"]}, **django_headers).json()
    assert unavailable["items"][0]["available_quantity"] == 0 and unavailable["items"][0]["missing_branch_count"] == 1
    financial = Client().get("/api/reports/financial", params, **django_headers)
    assert financial.status_code == 200, financial.json()
    expected_flow = Decimal("80") if scenario == "active" else Decimal("180") if scenario.startswith("cancel") else Decimal("280")
    assert Decimal(financial.json()["movements"]["total_net_flow"]) == expected_flow
    assert financial.json()["closings"]["shortages"] == 1
    detail = Client().get(f"/api/reports/financial/closings/{closing.json()['id']}", **django_headers)
    assert detail.status_code == 200 and detail.json()["opening_amount"] == "100.00"
    assert detail.json()["observations"] == "Faltante revisado"
