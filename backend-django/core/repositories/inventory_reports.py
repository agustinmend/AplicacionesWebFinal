from decimal import Decimal

from django.db.models import Count, DecimalField, ExpressionWrapper, F, IntegerField, Q, Sum, Value
from django.db.models.functions import Coalesce

from core.models import Branch, InventoryMovement, Product, ProductCategory


def get_product(product_id):
    return Product.objects.filter(pk=product_id).first()


def get_category(category_id):
    return ProductCategory.objects.filter(pk=category_id).first()


def list_categories():
    return ProductCategory.objects.order_by("name", "id")


def stock_queryset(filters, low_condition, expressions):
    query = Product.objects.filter(tracks_stock=True).select_related("category")
    if filters["category_id"] is not None:
        query = query.filter(category_id=filters["category_id"])
    if filters["product_id"] is not None:
        query = query.filter(pk=filters["product_id"])
    if filters["search"]:
        query = query.filter(Q(name__icontains=filters["search"]) | Q(brand__icontains=filters["search"]))
    branch_filter = Q(inventories__branch_id=filters["branch_id"]) if filters["branch_id"] is not None else Q()
    branch_count = 1 if filters["branch_id"] is not None else Branch.objects.count()
    query = query.annotate(
        available_quantity=Coalesce(Sum("inventories__available_quantity", filter=branch_filter), 0),
        reserved_quantity=Coalesce(Sum("inventories__reserved_quantity", filter=branch_filter), 0),
        defective_quantity=Coalesce(Sum("inventories__defective_quantity", filter=branch_filter), 0),
        minimum_stock=Coalesce(Sum("inventories__minimum_stock", filter=branch_filter), 0),
        inventory_count=Count("inventories", filter=branch_filter),
        low_branch_count=Count("inventories", filter=branch_filter & low_condition),
        missing_branch_count=Value(branch_count, output_field=IntegerField()) - Count("inventories", filter=branch_filter),
    )
    for name, expression in expressions.items():
        query = query.annotate(**{name: expression})
    if filters["stock_condition"] == "LOW_STOCK":
        query = query.filter(is_low_stock=True)
    elif filters["stock_condition"] == "NO_STOCK":
        query = query.filter(available_quantity=0)
    elif filters["stock_condition"] == "AVAILABLE":
        query = query.filter(available_quantity__gt=0)
    return query


def stock_totals(query):
    values = query.aggregate(products=Count("id"), low_stock_products=Count("id", filter=Q(is_low_stock=True)),
        unavailable_products=Count("id", filter=Q(available_quantity=0)),
        **{"total_" + field: Coalesce(Sum(field), 0) for field in ("available_quantity", "reserved_quantity", "defective_quantity")},
        **{"total_" + field: Coalesce(Sum(field), Value(Decimal("0.00")), output_field=DecimalField(max_digits=24, decimal_places=2))
           for field in ("available_value", "reserved_value", "defective_value")})
    return {field.removeprefix("total_"): value for field, value in values.items()}


def list_stock(query, offset, limit, sort_by, sort_order):
    total = query.count()
    direction = "-" if sort_order == "desc" else ""
    return list(query.order_by(direction + sort_by, direction + "id")[offset:offset + limit]), total


def movement_queryset(filters):
    query = InventoryMovement.objects.select_related("inventory__product__category", "inventory__branch", "order_item")
    for field, key in (("inventory__branch_id", "branch_id"), ("inventory__product_id", "product_id"), ("inventory__product__category_id", "category_id")):
        if filters[key] is not None:
            query = query.filter(**{field: filters[key]})
    if filters["starts_at"] is not None:
        query = query.filter(created_at__gte=filters["starts_at"])
    if filters["ends_at"] is not None:
        query = query.filter(created_at__lt=filters["ends_at"])
    if filters["search"]:
        query = query.filter(Q(inventory__product__name__icontains=filters["search"]) | Q(inventory__product__brand__icontains=filters["search"]))
    if filters["movement_type"]:
        query = query.filter(movement_type=filters["movement_type"])
    return query.annotate(total_cost=ExpressionWrapper(F("quantity") * F("unit_cost"), output_field=DecimalField(max_digits=24, decimal_places=2)))


def movement_totals(query):
    return query.aggregate(**{name: Coalesce(Sum(field, filter=Q(movement_type=kind)), default)
        for name, field, kind, default in (("defect_quantity", "quantity", "DEFECT", 0), ("loss_quantity", "quantity", "LOSS", 0),
            ("defect_cost", "total_cost", "DEFECT", Decimal("0.00")), ("loss_cost", "total_cost", "LOSS", Decimal("0.00")))})


def list_movements(query, offset, limit, sort_by, sort_order):
    total = query.count()
    direction = "-" if sort_order == "desc" else ""
    return list(query.order_by(direction + sort_by, direction + "id")[offset:offset + limit]), total
