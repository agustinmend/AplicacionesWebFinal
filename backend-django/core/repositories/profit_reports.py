from decimal import Decimal

from django.db.models import Count, DecimalField, ExpressionWrapper, F, OuterRef, Q, Subquery, Sum, TextField, Value
from django.db.models.functions import Cast, Coalesce

from core.models import CashExpense, InventoryMovement, Order, OrderItem, Payment


def _money(expression):
    return Coalesce(expression, Value(Decimal("0.00")), output_field=DecimalField(max_digits=24, decimal_places=2))


def _sum_rows(query, group_by, expression):
    return _money(Subquery(query.order_by().values(group_by).annotate(total=Sum(expression)).values("total")))


def order_queryset(filters, statuses, reference_field, expressions):
    query = Order.objects.filter(status__in=statuses).select_related("branch")
    if reference_field == "delivered_at":
        query = query.filter(delivered_at__isnull=False)
    if filters["branch_id"] is not None:
        query = query.filter(branch_id=filters["branch_id"])
    if filters["starts_at"] is not None:
        query = query.filter(**{reference_field + "__gte": filters["starts_at"]})
    if filters["ends_at"] is not None:
        query = query.filter(**{reference_field + "__lt": filters["ends_at"]})
    if filters["search"]:
        query = query.annotate(reference=Cast("id", output_field=TextField())).filter(Q(reference__icontains=filters["search"]) | Q(branch__name__icontains=filters["search"]))
    payments = Payment.objects.filter(order_id=OuterRef("pk"))
    items = OrderItem.objects.filter(order_id=OuterRef("pk"), quantity__gt=0)
    exits = InventoryMovement.objects.filter(order_item__order_id=OuterRef("pk"), movement_type="EXIT", from_reserved=True)
    query = query.annotate(
        paid_amount=_sum_rows(payments.filter(transaction_type="PAYMENT"), "order_id", F("amount")),
        refunded_amount=_sum_rows(payments.filter(transaction_type="REFUND"), "order_id", F("amount")),
        product_cost=_sum_rows(items, "order_id", F("quantity") * F("unit_cost")),
        subtotal=_sum_rows(items, "order_id", F("quantity") * F("unit_price")),
        consumed_material_cost=_sum_rows(exits, "order_item__order_id", F("quantity") * F("unit_cost")),
        reference_date=F(reference_field),
    )
    for name, expression in expressions.items():
        query = query.annotate(**{name: ExpressionWrapper(expression, output_field=DecimalField(max_digits=24, decimal_places=2))})
    return query


def summarize_orders(query):
    fields = ("subtotal", "discount_amount", "commercial_total", "paid_amount", "refunded_amount", "recognized_cost", "manufacturing_cost", "maximum_refundable")
    values = query.aggregate(count=Count("id"), potential_refund_count=Count("id", filter=Q(maximum_refundable__gt=0)),
                             **{"total_" + field: _money(Sum(field)) for field in fields})
    return {field.removeprefix("total_"): value for field, value in values.items()}


def list_orders(query, offset, limit, sort_by, sort_order):
    total = query.count()
    direction = "-" if sort_order == "desc" else ""
    return list(query.order_by(direction + sort_by, direction + "id")[offset:offset + limit]), total


def loss_totals(filters, covered_expression):
    query = InventoryMovement.objects.filter(movement_type__in=("DEFECT", "LOSS"))
    if filters["branch_id"] is not None:
        query = query.filter(inventory__branch_id=filters["branch_id"])
    if filters["starts_at"] is not None:
        query = query.filter(created_at__gte=filters["starts_at"])
    if filters["ends_at"] is not None:
        query = query.filter(created_at__lt=filters["ends_at"])
    if filters["search"]:
        query = query.annotate(reference=Cast("order_item__order_id", output_field=TextField())).filter(Q(reference__icontains=filters["search"]) | Q(inventory__branch__name__icontains=filters["search"]))
    query = query.annotate(movement_cost=ExpressionWrapper(F("quantity") * F("unit_cost"), output_field=DecimalField(max_digits=24, decimal_places=2)), covered_cost=covered_expression)
    return query.aggregate(defect_cost=_money(Sum("movement_cost", filter=Q(movement_type="DEFECT"))),
        loss_cost=_money(Sum("movement_cost", filter=Q(movement_type="LOSS"))), included_in_delivered_cost=_money(Sum("covered_cost")))


def expense_total(filters):
    query = CashExpense.objects.all()
    if filters["branch_id"] is not None:
        query = query.filter(branch_id=filters["branch_id"])
    if filters["starts_at"] is not None:
        query = query.filter(created_at__gte=filters["starts_at"])
    if filters["ends_at"] is not None:
        query = query.filter(created_at__lt=filters["ends_at"])
    if filters["search"]:
        query = query.filter(Q(description__icontains=filters["search"]) | Q(branch__name__icontains=filters["search"]))
    return query.aggregate(total=_money(Sum("amount")))["total"]
