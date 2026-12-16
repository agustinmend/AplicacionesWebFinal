from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier
from unittest.mock import patch

import pytest
from django.db import connection, connections
from sqlalchemy import URL

from app import create_app
from app.extensions import db
from app.services import orders as order_service
from core.models import Branch, CommercialPolicy, Customer, Inventory, InventoryMovement, Order, OrderItem, Product, ProductCategory, User
from test_support.auth import AUDIENCE, DOMAIN, ROLES_CLAIM

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def commercial(auth_jwks, token_factory, claims):
    database = connection.settings_dict
    app = create_app({"TESTING": True, "AUTH0_DOMAIN": DOMAIN, "AUTH0_AUDIENCE": AUDIENCE, "AUTH0_ROLES_CLAIM": ROLES_CLAIM,
                      "SQLALCHEMY_DATABASE_URI": URL.create("postgresql+psycopg", username=database["USER"], password=database["PASSWORD"], host=database["HOST"], port=int(database["PORT"]), database=database["NAME"]),
                      "SQLALCHEMY_ENGINE_OPTIONS": {"connect_args": {"options": "-csearch_path=content -clock_timeout=5000"}}})
    category, _ = ProductCategory.objects.get_or_create(name="Categoría pedidos concurrentes")
    products = [Product.objects.create(category=category, name=f"Producto pedidos concurrentes {index}", tracks_stock=True, cost=Decimal("10"), sale_price=Decimal("100")) for index in range(2)]
    branch = Branch.objects.create(name="Sucursal comercial concurrente", address="Prueba")
    customer = Customer.objects.create(full_name="Cliente concurrente", phone="70012345")
    User.objects.create(auth0_sub=claims["sub"], full_name="Responsable concurrente")
    CommercialPolicy.objects.get_or_create(pk=1, defaults={"default_markup_percentage": 30, "receptionist_sale_limit": 1000, "receptionist_max_discount": 20, "minimum_deposit_percentage": 50})
    for product in products:
        Inventory.objects.create(product=product, branch=branch, available_quantity=5)
    headers = {"Authorization": "Bearer " + token_factory(permissions=["create:orders", "read:orders", "update:orders"])}
    yield app, headers, {"customer_id": customer.pk, "branch_id": branch.pk, "items": [{"product_id": products[0].pk, "quantity": 4}], "discount": {"mode": "NONE"}}, products
    with app.app_context():
        db.engine.dispose()


def run_together(app, headers, calls, function_name):
    barrier = Barrier(2)
    original = getattr(order_service, function_name)

    def start_together(*args, **kwargs):
        barrier.wait(timeout=10)
        return original(*args, **kwargs)

    def request(call):
        method, path, data = call
        try:
            response = getattr(app.test_client(), method)(path, headers=headers, json=data)
            return response.status_code, response.json
        finally:
            connections.close_all()

    with patch.object(order_service, function_name, side_effect=start_together), ThreadPoolExecutor(max_workers=2) as executor:
        return list(executor.map(request, calls))


def test_concurrent_orders_cannot_reserve_same_stock(commercial):
    app, headers, data, products = commercial
    responses = run_together(app, headers, [("post", "/api/orders", data)] * 2, "create_order")
    assert sorted(status for status, _ in responses) == [201, 409], responses
    stock = Inventory.objects.get(product=products[0], branch_id=data["branch_id"])
    assert stock.available_quantity == 1 and stock.reserved_quantity == 4
    assert Order.objects.filter(branch_id=data["branch_id"]).count() == OrderItem.objects.filter(order__branch_id=data["branch_id"]).count() == InventoryMovement.objects.filter(inventory__branch_id=data["branch_id"], movement_type="RESERVE").count() == 1


def test_simultaneous_same_order_updates_do_not_duplicate_reservation(commercial):
    app, headers, data, products = commercial
    data = {**data, "items": [{"product_id": products[0].pk, "quantity": 2}]}
    first = app.test_client().post("/api/orders", headers=headers, json=data)
    assert first.status_code == 201
    updated = {**data, "items": [{"id": first.json["items"][0]["id"], "product_id": products[0].pk, "quantity": 4}]}
    responses = run_together(app, headers, [("put", f"/api/orders/{first.json['id']}", updated)] * 2, "update_order")
    assert [status for status, _ in responses] == [200, 200], responses
    stock = Inventory.objects.get(product=products[0], branch_id=data["branch_id"])
    assert stock.available_quantity == 1 and stock.reserved_quantity == 4
    assert list(InventoryMovement.objects.filter(order_item__order_id=first.json["id"], movement_type="RESERVE").order_by("id").values_list("quantity", flat=True)) == [2, 2]


def test_opposite_product_order_uses_consistent_locks(commercial):
    app, headers, data, products = commercial
    first = {**data, "items": [{"product_id": product.pk, "quantity": 2} for product in products]}
    second = {**first, "items": list(reversed(first["items"]))}
    responses = run_together(app, headers, [("post", "/api/orders", first), ("post", "/api/orders", second)], "create_order")
    assert [status for status, _ in responses] == [201, 201], responses
    assert all(stock.available_quantity == 1 and stock.reserved_quantity == 4 for stock in Inventory.objects.filter(branch_id=data["branch_id"]))
    assert InventoryMovement.objects.filter(inventory__branch_id=data["branch_id"]).count() == 4
