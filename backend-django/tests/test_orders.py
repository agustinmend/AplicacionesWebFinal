from decimal import Decimal

import pytest
from django.db import IntegrityError, connection, transaction

from core.models import Branch, Customer, Inventory, InventoryMovement, Order, OrderItem, Product, ProductCategory, User

pytestmark = pytest.mark.django_db


@pytest.fixture
def order():
    user = User.objects.create(auth0_sub="orders-model|user", full_name="Responsable")
    customer = Customer.objects.create(full_name="Cliente pedido", phone="70012345")
    return Order.objects.create(customer=customer, branch=Branch.objects.first(), created_by=user, order_type="DIRECT", origin="IN_STORE", status="REGISTERED", minimum_deposit_percentage=Decimal("50"))


def test_only_approved_columns_and_schema(order):
    expected = {"orders": {"id", "customer_id", "branch_id", "created_by_id", "promotion_id", "order_type", "origin", "status", "discount_amount", "discount_reason", "discount_applied_by_id", "minimum_deposit_percentage", "manufacturing_cost", "estimated_delivery_date", "delivered_at", "created_at"},
                "order_items": {"id", "order_id", "product_id", "prescription_id", "quantity", "unit_price", "unit_cost"}}
    with connection.cursor() as cursor:
        for table, columns in expected.items():
            cursor.execute("SELECT column_name FROM information_schema.columns WHERE table_schema='content' AND table_name=%s", [table])
            assert {row[0] for row in cursor.fetchall()} == columns
        cursor.execute("SET LOCAL search_path TO public")
    order.refresh_from_db()
    assert str(order) == f"Pedido {order.pk} - REGISTERED"
    assert order.discount_amount == order.manufacturing_cost == 0
    assert order.delivered_at is None


@pytest.mark.parametrize("field,value", [("order_type", "OTHER"), ("origin", "OTHER"), ("status", "OTHER"), ("discount_amount", -1), ("manufacturing_cost", -1), ("minimum_deposit_percentage", 0), ("minimum_deposit_percentage", 101)])
def test_order_constraints(order, field, value):
    with pytest.raises(IntegrityError), transaction.atomic():
        Order.objects.filter(pk=order.pk).update(**{field: value})


@pytest.mark.parametrize("field", ["quantity", "unit_price", "unit_cost"])
def test_item_constraints_and_nullable_movement_reference(order, field):
    product = Product.objects.create(category=ProductCategory.objects.first(), name="Detalle modelo", tracks_stock=True, cost=10, sale_price=20)
    values = {"order": order, "product": product, "quantity": 0, "unit_price": Decimal("20"), "unit_cost": Decimal("10")}
    item = OrderItem.objects.create(**values)
    assert item.quantity == 0
    with pytest.raises(IntegrityError), transaction.atomic():
        OrderItem.objects.filter(pk=item.pk).update(**{field: -1})
    stock = Inventory.objects.create(product=product, branch=order.branch)
    movement = InventoryMovement.objects.create(inventory=stock, order_item=item, movement_type="RESERVE", quantity=1, unit_cost=10, performed_by=order.created_by)
    assert movement.order_item_id == item.id
    assert InventoryMovement._meta.get_field("order_item").null
