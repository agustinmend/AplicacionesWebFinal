from decimal import Decimal

from django.db.models import Count, DecimalField, ExpressionWrapper, Q, Sum, Value
from django.db.models.functions import Coalesce

from core.models import CashClosing


def closing_totals(filters, difference_expression):
    query = CashClosing.objects.all()
    if filters["branch_id"] is not None:
        query = query.filter(branch_id=filters["branch_id"])
    if filters["date_from"] is not None:
        query = query.filter(closing_date__gte=filters["date_from"])
    if filters["date_to"] is not None:
        query = query.filter(closing_date__lte=filters["date_to"])
    query = query.annotate(difference=ExpressionWrapper(difference_expression, output_field=DecimalField(max_digits=24, decimal_places=2)))
    return query.aggregate(count=Count("id"), shortages=Count("id", filter=Q(difference__lt=0)),
        surpluses=Count("id", filter=Q(difference__gt=0)), balanced=Count("id", filter=Q(difference=0)),
        shortage_amount=Coalesce(Sum("difference", filter=Q(difference__lt=0)), Value(Decimal("0.00"))),
        surplus_amount=Coalesce(Sum("difference", filter=Q(difference__gt=0)), Value(Decimal("0.00"))))
