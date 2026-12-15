from datetime import datetime, timezone
from decimal import Decimal
from importlib import import_module

import pytest
from django.apps import apps
from django.db import IntegrityError, connection, transaction

from core.models import Branch, Inventory, InventoryMovement, Product, ProductCategory, User

pytestmark = pytest.mark.django_db


@pytest.fixture
def stock():
    branch = Branch.objects.first()
    product = Product.objects.create(category=ProductCategory.objects.first(), name="Inventario de prueba", cost=Decimal("10"), sale_price=Decimal("20"), tracks_stock=True)
    return Inventory.objects.create(product=product, branch=branch)


def test_exact_columns_and_demo_catalog():
    expected = {"branches": {"id", "name", "address", "phone"},
                "inventory": {"id", "product_id", "branch_id", "available_quantity", "reserved_quantity", "defective_quantity", "minimum_stock"},
                "inventory_movements": {"id", "inventory_id", "order_item_id", "movement_type", "from_reserved", "quantity", "unit_cost", "reason", "performed_by_id", "created_at"}}
    with connection.cursor() as cursor:
        for table, columns in expected.items():
            cursor.execute("SELECT column_name FROM information_schema.columns WHERE table_schema='content' AND table_name=%s", [table])
            assert {row[0] for row in cursor.fetchall()} == columns
    branch = Branch.objects.get(name="Sucursal de demostración")
    assert "demostración" in branch.address and branch.phone is None
    migration = import_module("core.migrations.0008_demo_branch")
    with connection.schema_editor() as editor:
        migration.initialize_branch(apps, editor)
    assert Branch.objects.filter(name=branch.name).count() == 1
    assert Inventory.objects.count() == InventoryMovement.objects.count() == 0


@pytest.mark.parametrize("field", ["available_quantity", "reserved_quantity", "defective_quantity", "minimum_stock"])
def test_nonnegative_stock_constraints(stock, field):
    with pytest.raises(IntegrityError), transaction.atomic():
        Inventory.objects.filter(pk=stock.pk).update(**{field: -1})


def test_unique_pair_defaults_and_branch_independence(stock):
    assert (stock.available_quantity, stock.reserved_quantity, stock.defective_quantity, stock.minimum_stock) == (0, 0, 0, 0)
    with pytest.raises(IntegrityError), transaction.atomic():
        Inventory.objects.create(product=stock.product, branch=stock.branch)
    other = Branch.objects.create(name="Otra de prueba", address="Demostración")
    Inventory.objects.create(product=stock.product, branch=other, available_quantity=5)
    assert Inventory.objects.count() == 2


@pytest.mark.parametrize("field,value", [("quantity", 0), ("quantity", -1), ("unit_cost", Decimal("-1")), ("movement_type", "UNKNOWN")])
def test_movement_constraints(stock, field, value):
    user = User.objects.create(auth0_sub="inventory-schema|user", full_name="Administrador")
    values = {"inventory": stock, "movement_type": "ENTRY", "quantity": 5, "unit_cost": Decimal("10"), "performed_by": user}
    values[field] = value
    with pytest.raises(IntegrityError), transaction.atomic():
        InventoryMovement.objects.create(**values)


def test_schema_and_historical_cost(stock):
    user = User.objects.create(auth0_sub="inventory-schema|historical", full_name="Administrador")
    with connection.cursor() as cursor:
        cursor.execute("SET LOCAL search_path TO public")
    movement = InventoryMovement.objects.create(inventory=stock, movement_type="LOSS", quantity=2, unit_cost=Decimal("10"), performed_by=user, reason="Motivo")
    stock.product.cost = Decimal("99")
    stock.product.save()
    movement.refresh_from_db()
    assert movement.unit_cost * movement.quantity == Decimal("20")
    assert not movement.from_reserved and movement.created_at.tzinfo is not None
