from django.db import connection
from django.db.models import Sum

from core.models import (
    Branch, CashClosing, CashExpense, CommercialPolicy, Customer, Inventory,
    InventoryMovement, Order, OrderItem, Payment, Prescription, Product, ProductCategory, Promotion, User,
)


def lock_generation():
    with connection.cursor() as cursor:
        cursor.execute("SELECT pg_try_advisory_xact_lock(130013)")
        acquired = cursor.fetchone()[0]
        if acquired:
            cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")
        return acquired


def insert(model, rows, batch_size):
    return model.objects.bulk_create(rows, batch_size=batch_size)


def policy_and_categories():
    return CommercialPolicy.objects.filter(pk=1).first(), list(ProductCategory.objects.order_by("id"))


def user_for_identity(identity, create):
    if create:
        return User.objects.get_or_create(auth0_sub=identity["auth0_sub"], defaults={
            "full_name": identity["full_name"], "email": identity.get("email"),
        })[0]
    return User.objects.filter(auth0_sub=identity["auth0_sub"]).first()


def customer_for_user(user_id):
    return Customer.objects.filter(user_id=user_id).first()


def has_generated_data():
    return (Branch.objects.filter(name__startswith="[DEMO-013 ").exists()
            or Customer.objects.filter(full_name__startswith="[DEMO-013 ").exists()
            or Product.objects.filter(name__startswith="[DEMO-013 ").exists())


def customers(prefix, offset, limit):
    return list(Customer.objects.filter(full_name__startswith=prefix).order_by("id")[offset:offset + limit])


def products(prefix, offset, limit):
    return list(Product.objects.filter(name__startswith=prefix + " Producto ").order_by("id")[offset:offset + limit])


def inventories(product_ids):
    return {row.product_id: row for row in Inventory.objects.filter(product_id__in=product_ids)}


def promotions(prefix, offset, limit):
    return list(Promotion.objects.filter(name__startswith=prefix).order_by("id")[offset:offset + limit])


def counts(prefix):
    branches = Branch.objects.filter(name__startswith=prefix)
    orders = Order.objects.filter(branch__in=branches)
    return {
        "customers": Customer.objects.filter(full_name__startswith=prefix).count(),
        "products": Product.objects.filter(name__startswith=prefix).count(),
        "promotions": Promotion.objects.filter(name__startswith=prefix).count(),
        "inventory": Inventory.objects.filter(branch__in=branches).count(),
        "inventory_movements": InventoryMovement.objects.filter(inventory__branch__in=branches).count(),
        "prescriptions": Prescription.objects.filter(branch__in=branches).count(),
        "orders": orders.count(), "order_items": OrderItem.objects.filter(order__in=orders).count(),
        "payments": Payment.objects.filter(order__in=orders).count(),
        "cash_expenses": CashExpense.objects.filter(branch__in=branches).count(),
        "cash_closings": CashClosing.objects.filter(branch__in=branches).count(),
        "branches": branches.count(), "users": User.objects.count(),
        "product_categories": ProductCategory.objects.count(), "commercial_policies": CommercialPolicy.objects.count(),
    }


def branches(prefix):
    return list(Branch.objects.filter(name__startswith=prefix).order_by("id"))


def financial_day_rows(branch_ids, start, end):
    payments = Payment.objects.filter(order__branch_id__in=branch_ids, created_at__gte=start, created_at__lt=end).values(
        "order__branch_id", "transaction_type", "payment_method"
    ).annotate(total=Sum("amount"))
    expenses = CashExpense.objects.filter(branch_id__in=branch_ids, created_at__gte=start, created_at__lt=end).values(
        "branch_id"
    ).annotate(total=Sum("amount"))
    return list(payments), list(expenses)


def inventory_totals(prefix):
    with connection.chunked_cursor() as cursor:
        cursor.execute("""
            SELECT i.id, p.cost,
              SUM(CASE WHEN m.movement_type='ENTRY' THEN m.quantity
                       WHEN m.movement_type='RESERVE' THEN -m.quantity
                       WHEN m.movement_type='RELEASE' THEN m.quantity
                       WHEN m.movement_type IN ('EXIT','DEFECT','LOSS') AND NOT m.from_reserved THEN -m.quantity ELSE 0 END),
              SUM(CASE WHEN m.movement_type='RESERVE' THEN m.quantity
                       WHEN m.movement_type IN ('RELEASE','EXIT','DEFECT','LOSS') AND m.from_reserved THEN -m.quantity ELSE 0 END),
              SUM(CASE WHEN m.movement_type='DEFECT' THEN m.quantity ELSE 0 END)
            FROM content.inventory i JOIN content.branches b ON b.id=i.branch_id
            JOIN content.products p ON p.id=i.product_id
            JOIN content.inventory_movements m ON m.inventory_id=i.id
            WHERE b.name LIKE %s GROUP BY i.id, p.cost ORDER BY i.id
        """, [prefix + "%"])
        while rows := cursor.fetchmany(1000):
            yield from rows


def update_inventories(rows, batch_size):
    Inventory.objects.bulk_update(rows, ["available_quantity", "reserved_quantity", "defective_quantity"], batch_size=batch_size)


def invalid_rows(sql, prefix, parameters=()):
    with connection.cursor() as cursor:
        cursor.execute(sql, [prefix + "%", *parameters])
        return cursor.fetchone()[0]
