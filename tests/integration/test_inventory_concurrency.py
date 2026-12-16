from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from threading import Barrier
from unittest.mock import patch

import pytest
from django.db import connection, connections
from sqlalchemy import URL

from app import create_app
from app.extensions import db
from app.repositories import inventory as inventory_repository
from core.models import Branch, Inventory, InventoryMovement, Product, ProductCategory, User
from test_support.auth import AUDIENCE, DOMAIN, ROLES_CLAIM

pytestmark = pytest.mark.django_db(transaction=True)


@pytest.fixture
def concurrent_inventory(auth_jwks, token_factory, claims):
    database = connection.settings_dict
    app = create_app({"TESTING": True, "AUTH0_DOMAIN": DOMAIN, "AUTH0_AUDIENCE": AUDIENCE, "AUTH0_ROLES_CLAIM": ROLES_CLAIM,
                      "SQLALCHEMY_DATABASE_URI": URL.create("postgresql+psycopg", username=database["USER"], password=database["PASSWORD"], host=database["HOST"], port=int(database["PORT"]), database=database["NAME"]),
                      "SQLALCHEMY_ENGINE_OPTIONS": {"connect_args": {"options": "-csearch_path=content -clock_timeout=5000"}}})
    category, _ = ProductCategory.objects.get_or_create(name="Categoría concurrente")
    product = Product.objects.create(category=category, name="Producto concurrente", tracks_stock=True, cost=Decimal("10"), sale_price=Decimal("20"))
    branch = Branch.objects.create(name="Sucursal concurrente", address="Datos de prueba")
    User.objects.create(auth0_sub=claims["sub"], full_name="Administrador de prueba")
    token = token_factory(permissions=["read:inventory", "create:inventory-movements", "update:inventory", "read:costs"])
    yield app, {"Authorization": "Bearer " + token}, {"product_id": product.pk, "branch_id": branch.pk}
    with app.app_context():
        db.engine.dispose()


def simultaneous(app, headers, calls):
    barrier = Barrier(2)
    original = inventory_repository.lock_inventory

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

    with patch.object(inventory_repository, "lock_inventory", side_effect=lock_together), ThreadPoolExecutor(max_workers=2) as executor:
        return list(executor.map(request, calls))


def test_concurrent_first_entries_create_one_inventory_and_add_both_quantities(concurrent_inventory):
    app, headers, ids = concurrent_inventory
    responses = simultaneous(app, headers, [("post", "/api/inventory/entries", {**ids, "quantity": quantity, "unit_cost": "10"}) for quantity in (5, 7)])
    assert [status for status, _ in responses] == [201, 201], responses
    assert Inventory.objects.filter(**ids).count() == 1
    stock = Inventory.objects.get(**ids)
    assert stock.available_quantity == 12
    assert InventoryMovement.objects.filter(inventory=stock).count() == 2


def test_concurrent_adjustments_cannot_consume_the_same_remaining_units(concurrent_inventory):
    app, headers, ids = concurrent_inventory
    stock = Inventory.objects.create(**ids, available_quantity=5)
    responses = simultaneous(app, headers, [("post", "/api/inventory/adjustments", {**ids, "movement_type": kind, "quantity": 4, "reason": "Prueba concurrente"}) for kind in ("DEFECT", "LOSS")])
    assert sorted(status for status, _ in responses) == [201, 409], responses
    stock.refresh_from_db()
    assert stock.available_quantity == 1
    assert InventoryMovement.objects.filter(inventory=stock).count() == 1
    winner = InventoryMovement.objects.get(inventory=stock)
    assert stock.defective_quantity == (4 if winner.movement_type == "DEFECT" else 0)


def test_first_entry_and_minimum_configuration_share_one_row(concurrent_inventory):
    app, headers, ids = concurrent_inventory
    responses = simultaneous(app, headers, [("post", "/api/inventory/entries", {**ids, "quantity": 5, "unit_cost": "10"}),
                                           ("put", "/api/inventory/minimum-stock", {**ids, "minimum_stock": 3})])
    assert [status for status, _ in responses] == [201, 200], responses
    stock = Inventory.objects.get(**ids)
    assert stock.available_quantity == 5 and stock.minimum_stock == 3
    assert InventoryMovement.objects.filter(inventory=stock).count() == 1
