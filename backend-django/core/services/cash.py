from datetime import datetime, time, timedelta, timezone as datetime_timezone
from decimal import Decimal, ROUND_HALF_UP
from zoneinfo import ZoneInfo

from django.db import IntegrityError, transaction
from django.utils import timezone

from core.repositories import branches, cash as repository
from .errors import BusinessRuleError, ConflictError, NotFoundError, ValidationError
from .validation import CENT, MONEY_MAX, editable_fields, pagination, parse_date, parse_decimal, parse_id

BUSINESS_ZONE = ZoneInfo("America/La_Paz")
TOTAL_FIELDS = ("cash_income", "cash_expenses", "cash_refunds", "qr_income", "qr_refunds")
MOVEMENT_TYPES = ("CASH_PAYMENT", "QR_PAYMENT", "CASH_REFUND", "QR_REFUND", "CASH_EXPENSE")


def day_bounds(day):
    return day_start(day), day_start(day + timedelta(days=1))


def day_start(day):
    return datetime.combine(day, time.min, BUSINESS_ZONE).astimezone(datetime_timezone.utc)


def calculate_balance(totals, opening, counted=None):
    net_cash = cash_movement(totals["cash_income"], totals["cash_expenses"], totals["cash_refunds"]).quantize(CENT, rounding=ROUND_HALF_UP)
    expected = expected_cash(opening, net_cash).quantize(CENT, rounding=ROUND_HALF_UP)
    return {**totals, "opening_amount": opening, "counted_amount": counted, "expected_cash": expected,
            "difference": (counted - expected).quantize(CENT, rounding=ROUND_HALF_UP) if counted is not None else None,
            "net_cash": net_cash, "net_qr": (totals["qr_income"] - totals["qr_refunds"]).quantize(CENT, rounding=ROUND_HALF_UP)}


def cash_movement(income, expenses, refunds):
    return income - expenses - refunds


def expected_cash(opening, net_cash):
    return opening + net_cash


def period_summary(branch_id, starts_at, ends_at):
    values = repository.period_totals(branch_id, starts_at, ends_at)
    values["cash_expenses"] = values.pop("cash_expense_total")
    return calculate_balance(values, Decimal("0.00"))


def _totals(branch_id, day):
    values = repository.daily_totals(branch_id, *day_bounds(day))
    values["cash_expenses"] = values.pop("cash_expense_total")
    return values


def _branch(value):
    branch = branches.get_branch(parse_id(value, "branch_id"))
    if branch is None:
        raise NotFoundError("Sucursal no encontrada.")
    return branch


def _closing_date(value):
    day = parse_date(value, "date")
    if day > timezone.localdate(timezone=BUSINESS_ZONE):
        raise ValidationError("No se puede cerrar una fecha futura.", {"date": "Selecciona una jornada actual o anterior."})
    return day


def list_branches():
    return branches.list_branches()


def register_expense(data, user_id):
    editable_fields(data, {"branch_id", "amount", "description"})
    amount = parse_decimal(data["amount"], "amount", minimum=CENT)
    description = data["description"]
    if not isinstance(description, str) or not description.strip():
        raise ValidationError("La descripción es obligatoria.", {"description": "Describe el egreso."})
    with transaction.atomic():
        branch = _branch(data["branch_id"])
        return repository.add_expense(branch.id, amount, description.strip(), user_id, timezone.now())


def daily_summary(branch_id, date, opening_amount="0", counted_amount=None):
    branch = _branch(branch_id)
    day = _closing_date(date)
    opening = parse_decimal(opening_amount, "opening_amount")
    counted = None if counted_amount in (None, "") else parse_decimal(counted_amount, "counted_amount")
    totals = _totals(branch.id, day)
    closing = repository.find_closing(branch.id, day)
    changed = closing is not None and any(getattr(closing, field) != totals[field] for field in TOTAL_FIELDS)
    return branch, day, calculate_balance(totals, opening, counted), closing, changed


def register_closing(data, user_id):
    editable_fields(data, {"branch_id", "closing_date", "opening_amount", "counted_amount"}, {"observations"})
    day = _closing_date(data["closing_date"])
    opening = parse_decimal(data["opening_amount"], "opening_amount")
    counted = parse_decimal(data["counted_amount"], "counted_amount")
    observations = data.get("observations")
    if observations is not None and not isinstance(observations, str):
        raise ValidationError("Las observaciones deben ser texto.")
    if observations is not None:
        observations = observations.strip() or None
    try:
        with transaction.atomic():
            branch = _branch(data["branch_id"])
            if repository.find_closing(branch.id, day) is not None:
                raise ConflictError("Ya existe un cierre para esta sucursal y jornada.")
            totals = _totals(branch.id, day)
            if any(value > MONEY_MAX for value in totals.values()):
                raise BusinessRuleError("Los importes de la jornada superan el rango admitido por el cierre.")
            return repository.add_closing(branch.id, day, opening, counted, observations, user_id, timezone.now(), totals)
    except IntegrityError as error:
        if getattr(getattr(error.__cause__, "diag", None), "constraint_name", None) == "cash_closing_branch_date":
            raise ConflictError("Ya existe un cierre para esta sucursal y jornada.") from error
        raise


def get_closing(closing_id):
    closing = repository.get_closing(parse_id(closing_id, "closing_id"))
    if closing is None:
        raise NotFoundError("Cierre no encontrado.")
    totals = _totals(closing.branch_id, closing.closing_date)
    changed = any(getattr(closing, field) != totals[field] for field in TOTAL_FIELDS)
    return closing, calculate_balance(totals, closing.opening_amount, closing.counted_amount), changed


def _filters(branch_id, starts_on, ends_on):
    branch_id = _branch(branch_id).id if branch_id not in (None, "") else None
    start = parse_date(starts_on, "starts_on") if starts_on else None
    end = parse_date(ends_on, "ends_on") if ends_on else None
    if start is not None and end is not None and end < start:
        raise ValidationError("El fin del período no puede ser anterior al inicio.")
    if end is not None:
        try:
            end += timedelta(days=1)
        except OverflowError as error:
            raise ValidationError("El fin del período está fuera del rango admitido.") from error
    return branch_id, start, end


def list_movements(branch_id=None, starts_on=None, ends_on=None, search="", movement_type=None, page="1", limit="20", sort_by="created_at", sort_order="desc"):
    page, limit = pagination(page, limit, sort_by, sort_order, ("created_at", "amount", "movement_type"))
    branch_id, start, end = _filters(branch_id, starts_on, ends_on)
    if movement_type not in (None, "", *MOVEMENT_TYPES):
        raise ValidationError("Tipo de movimiento inválido.")
    items, total = repository.list_movements(branch_id, day_start(start) if start else None,
        day_start(end) if end else None, search.strip(), movement_type, (page - 1) * limit, limit, sort_by, sort_order)
    return items, total, page, limit


def list_expenses(branch_id=None, starts_on=None, ends_on=None, search="", page="1", limit="20", sort_by="created_at", sort_order="desc"):
    page, limit = pagination(page, limit, sort_by, sort_order, ("created_at", "amount"))
    branch_id, start, end = _filters(branch_id, starts_on, ends_on)
    items, total = repository.list_expenses(branch_id, day_start(start) if start else None,
        day_start(end) if end else None, search.strip(), (page - 1) * limit, limit, sort_by, sort_order)
    return items, total, page, limit


def list_closings(branch_id=None, starts_on=None, ends_on=None, search="", has_difference=None, page="1", limit="20", sort_by="closing_date", sort_order="desc"):
    page, limit = pagination(page, limit, sort_by, sort_order, ("closing_date", "created_at", "difference"))
    branch_id, start, end = _filters(branch_id, starts_on, ends_on)
    if has_difference not in (None, "", "true", "false"):
        raise ValidationError("Filtro de diferencias inválido.")
    has_difference = None if has_difference in (None, "") else has_difference == "true"
    items, total = repository.list_closings(branch_id, start, end, search.strip(), has_difference, (page - 1) * limit, limit, sort_by, sort_order)
    return items, total, page, limit
