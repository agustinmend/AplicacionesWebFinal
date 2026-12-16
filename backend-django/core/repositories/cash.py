from decimal import Decimal

from django.db.models import BigIntegerField, Case, CharField, DecimalField, ExpressionWrapper, F, OuterRef, Q, Subquery, Sum, TextField, Value, When
from django.db.models.functions import Cast, Coalesce

from core.models import Branch, CashClosing, CashExpense, Payment


def _payment_total(starts_at, ends_at, transaction_type, method):
    query = Payment.objects.filter(order__branch_id=OuterRef("pk"), transaction_type=transaction_type, payment_method=method)
    query = _period(query, "order__branch_id", "created_at", None, starts_at, ends_at)
    query = query.order_by().values("order__branch_id").annotate(total=Sum("amount")).values("total")
    return Coalesce(Subquery(query), Value(Decimal("0.00")), output_field=DecimalField(max_digits=20, decimal_places=2))


def daily_totals(branch_id, starts_at, ends_at):
    return _totals_query(branch_id, starts_at, ends_at).values("cash_income", "cash_refunds", "qr_income", "qr_refunds", "cash_expense_total").get()


def period_totals(branch_id, starts_at, ends_at):
    query = _totals_query(branch_id, starts_at, ends_at)
    values = query.aggregate(**{"total_" + field: Coalesce(Sum(field), Value(Decimal("0.00")), output_field=DecimalField(max_digits=20, decimal_places=2))
        for field in ("cash_income", "cash_refunds", "qr_income", "qr_refunds", "cash_expense_total")})
    return {field.removeprefix("total_"): value for field, value in values.items()}


def _totals_query(branch_id, starts_at, ends_at):
    expenses = CashExpense.objects.filter(branch_id=OuterRef("pk"))
    expenses = _period(expenses, "branch_id", "created_at", None, starts_at, ends_at)
    expenses = expenses.order_by().values("branch_id").annotate(total=Sum("amount")).values("total")
    query = Branch.objects.filter(pk=branch_id) if branch_id is not None else Branch.objects.all()
    return query.annotate(
        cash_income=_payment_total(starts_at, ends_at, "PAYMENT", "CASH"),
        cash_refunds=_payment_total(starts_at, ends_at, "REFUND", "CASH"),
        qr_income=_payment_total(starts_at, ends_at, "PAYMENT", "QR"),
        qr_refunds=_payment_total(starts_at, ends_at, "REFUND", "QR"),
        cash_expense_total=Coalesce(Subquery(expenses), Value(Decimal("0.00")), output_field=DecimalField(max_digits=20, decimal_places=2)),
    )


def add_expense(branch_id, amount, description, user_id, created_at):
    return CashExpense.objects.create(branch_id=branch_id, amount=amount, description=description, created_by_id=user_id, created_at=created_at)


def add_closing(branch_id, closing_date, opening_amount, counted_amount, observations, user_id, created_at, totals):
    return CashClosing.objects.create(branch_id=branch_id, closing_date=closing_date, opening_amount=opening_amount,
        counted_amount=counted_amount, observations=observations, closed_by_id=user_id, created_at=created_at, **totals)


def find_closing(branch_id, closing_date):
    return CashClosing.objects.select_related("branch", "closed_by").filter(branch_id=branch_id, closing_date=closing_date).first()


def get_closing(closing_id):
    return CashClosing.objects.select_related("branch", "closed_by").filter(pk=closing_id).first()


def _period(query, branch_field, date_field, branch_id, starts_at, ends_at):
    if branch_id is not None:
        query = query.filter(**{branch_field: branch_id})
    if starts_at is not None:
        query = query.filter(**{date_field + "__gte": starts_at})
    if ends_at is not None:
        query = query.filter(**{date_field + "__lt": ends_at})
    return query


def list_expenses(branch_id, starts_at, ends_at, search, offset, limit, sort_by, sort_order):
    query = _period(CashExpense.objects.select_related("branch", "created_by"), "branch_id", "created_at", branch_id, starts_at, ends_at)
    if search:
        query = query.filter(description__icontains=search)
    total = query.count()
    direction = "-" if sort_order == "desc" else ""
    return list(query.order_by(direction + sort_by, direction + "id")[offset:offset + limit]), total


def list_movements(branch_id, starts_at, ends_at, search, movement_type, offset, limit, sort_by, sort_order):
    payments = _period(Payment.objects.all(), "order__branch_id", "created_at", branch_id, starts_at, ends_at)
    expenses = _period(CashExpense.objects.all(), "branch_id", "created_at", branch_id, starts_at, ends_at)
    payments = payments.annotate(
        movement_type=Case(
            When(transaction_type="PAYMENT", payment_method="CASH", then=Value("CASH_PAYMENT")),
            When(transaction_type="PAYMENT", payment_method="QR", then=Value("QR_PAYMENT")),
            When(transaction_type="REFUND", payment_method="CASH", then=Value("CASH_REFUND")),
            default=Value("QR_REFUND"), output_field=CharField(),
        ), branch_id=F("order__branch_id"), branch_name=F("order__branch__name"), description=Value(None, output_field=TextField()),
    )
    expenses = expenses.annotate(movement_type=Value("CASH_EXPENSE", output_field=CharField()), branch_name=F("branch__name"), order_id=Value(None, output_field=BigIntegerField()))
    if search:
        payments = payments.annotate(reference=Cast("order_id", output_field=TextField())).filter(reference__icontains=search)
        expenses = expenses.filter(description__icontains=search)
    if movement_type:
        payments = payments.filter(movement_type=movement_type)
        expenses = expenses.filter(movement_type=movement_type)
    fields = ("id", "movement_type", "created_at", "amount", "branch_id", "branch_name", "order_id", "description")
    query = payments.order_by().values(*fields).union(expenses.order_by().values(*fields), all=True)
    total = query.count()
    direction = "-" if sort_order == "desc" else ""
    return list(query.order_by(direction + sort_by, direction + "id", "movement_type")[offset:offset + limit]), total


def list_closings(branch_id, starts_on, ends_on, search, has_difference, offset, limit, sort_by, sort_order):
    query = _period(CashClosing.objects.select_related("branch", "closed_by"), "branch_id", "closing_date", branch_id, starts_on, ends_on)
    query = query.annotate(difference=ExpressionWrapper(F("counted_amount") - F("opening_amount") - F("cash_income") + F("cash_expenses") + F("cash_refunds"), output_field=DecimalField(max_digits=20, decimal_places=2)))
    if search:
        query = query.filter(Q(observations__icontains=search) | Q(branch__name__icontains=search) | Q(closed_by__full_name__icontains=search))
    if has_difference is not None:
        query = query.exclude(difference=0) if has_difference else query.filter(difference=0)
    total = query.count()
    direction = "-" if sort_order == "desc" else ""
    return list(query.order_by(direction + sort_by, direction + "id")[offset:offset + limit]), total
