import io
import json
from datetime import date
from decimal import Decimal

import pytest
from django.core.management import call_command
from django.db import connection
from django.test import Client, override_settings
from sqlalchemy import URL

from app import create_app
from app.extensions import db
from core.models import (Branch, CashClosing, CashExpense, CommercialPolicy, Customer, Inventory, InventoryMovement,
                         Order, OrderItem, Payment, Prescription, Product, ProductCategory, Promotion, User)
from test_support.auth import AUDIENCE, DOMAIN, ROLES_CLAIM

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture(autouse=True)
def remove_only_generated_test_rows(claims):
    yield
    assert connection.settings_dict["NAME"].startswith("test_")
    branches = Branch.objects.filter(name__startswith="[DEMO-013 42]")
    orders = Order.objects.filter(branch__in=branches)
    Payment.objects.filter(order__in=orders).delete()
    InventoryMovement.objects.filter(inventory__branch__in=branches).delete()
    OrderItem.objects.filter(order__in=orders).delete()
    orders.delete()
    Prescription.objects.filter(branch__in=branches).delete()
    CashClosing.objects.filter(branch__in=branches).delete()
    CashExpense.objects.filter(branch__in=branches).delete()
    Inventory.objects.filter(branch__in=branches).delete()
    Promotion.objects.filter(name__startswith="[DEMO-013 42]").delete()
    Product.objects.filter(name__startswith="[DEMO-013 42]").delete()
    Customer.objects.filter(full_name__startswith="[DEMO-013 42]").delete()
    branches.delete()
    User.objects.filter(auth0_sub__startswith="seed-integration|").delete()
    User.objects.filter(auth0_sub=claims["sub"]).delete()


def test_generated_data_supports_both_api_and_two_customer_identities(tmp_path, claims, auth_jwks, token_factory):
    for name in ("Monturas", "Lentes", "Servicios"):
        ProductCategory.objects.get_or_create(name=name)
    CommercialPolicy.objects.get_or_create(id=1, defaults={"default_markup_percentage": 30,
        "receptionist_sale_limit": 1000, "receptionist_max_discount": 20, "minimum_deposit_percentage": 50})
    identities = {key: {"auth0_sub": "seed-integration|" + key, "full_name": key}
                  for key in ("admin", "receptionist", "optometrist")}
    identities["customers"] = [{"auth0_sub": claims["sub"] if i == 0 else f"seed-integration|customer-{i}", "full_name": f"Cliente {i}"} for i in range(3)]
    path = tmp_path / "identities.json"
    path.write_text(json.dumps(identities), encoding="utf-8")
    call_command("seed_data", count=32, seed=42, branches=4, batch_size=7, start_date=date(2023, 1, 1), end_date=date(2026, 12, 1),
        identities=str(path), stdout=io.StringIO())
    database = connection.settings_dict
    flask = create_app({"TESTING": True, "AUTH0_DOMAIN": DOMAIN, "AUTH0_AUDIENCE": AUDIENCE, "AUTH0_ROLES_CLAIM": ROLES_CLAIM,
        "SQLALCHEMY_DATABASE_URI": URL.create("postgresql+psycopg", username=database["USER"], password=database["PASSWORD"],
            host=database["HOST"], port=int(database["PORT"]), database=database["NAME"])})
    client = flask.test_client()
    customer = Customer.objects.get(user__auth0_sub=claims["sub"])
    permissions = ["read:customers", "read:products", "read:inventory", "read:prescriptions", "read:orders", "read:payments",
                   "read:cash", "read:profits", "read:inventory-report", "read:financial-report", "read:costs"]
    staff_token = token_factory(sub=identities["admin"]["auth0_sub"], permissions=permissions, **{ROLES_CLAIM: ["ADMIN"]})
    header = {"Authorization": "Bearer " + staff_token}
    assert client.get("/api/catalog/products").status_code == 200
    for endpoint in ("customers", "products", "inventory", "prescriptions", "orders"):
        response = client.get("/api/" + endpoint, headers=header)
        assert response.status_code == 200, (endpoint, response.json)
    paid_order = Order.objects.filter(payments__transaction_type="PAYMENT").first()
    assert client.get(f"/api/orders/{paid_order.id}/payments", headers=header).status_code == 200
    own_permissions = ["read:own-orders", "read:own-prescriptions", "create:own-orders"]
    customer_token = token_factory(permissions=own_permissions, **{ROLES_CLAIM: ["CUSTOMER"]})
    own_header = {"Authorization": "Bearer " + customer_token}
    for endpoint in ("orders", "prescriptions"):
        assert client.get("/api/me/" + endpoint, headers=own_header).status_code == 200
    own_order = Order.objects.filter(customer=customer).first()
    other_token = token_factory(sub=identities["customers"][1]["auth0_sub"], permissions=own_permissions, **{ROLES_CLAIM: ["CUSTOMER"]})
    assert client.get(f"/api/me/orders/{own_order.id}", headers={"Authorization": "Bearer " + other_token}).status_code == 404
    with override_settings(AUTH0_DOMAIN=DOMAIN, AUTH0_AUDIENCE=AUDIENCE, AUTH0_ROLES_CLAIM=ROLES_CLAIM):
        django = Client()
        for endpoint in ("cash/movements", "cash/closings", "reports/profits", "reports/inventory", "reports/financial"):
            response = django.get("/api/" + endpoint, HTTP_AUTHORIZATION="Bearer " + staff_token)
            assert response.status_code == 200, (endpoint, response.content)
    assert CommercialPolicy.objects.get(pk=1).minimum_deposit_percentage == Decimal("50")
    with flask.app_context():
        db.session.remove()
        db.engine.dispose()
