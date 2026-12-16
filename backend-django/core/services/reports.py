from datetime import timedelta
from decimal import Decimal, ROUND_HALF_UP

from django.db.models import BooleanField, Case, DecimalField, ExpressionWrapper, F, Q, Value, When
from django.db.models.functions import Greatest

from core.repositories import branches, financial_reports, inventory_reports, profit_reports
from . import cash
from .errors import NotFoundError, ValidationError
from .validation import CENT, pagination, parse_date, parse_id

ACTIVE_STATUSES = ("PENDING_REVIEW", "REGISTERED", "CONFIRMED", "IN_MANUFACTURING", "READY")
PROFIT_GROUPS = {"DELIVERED": (("DELIVERED",), "delivered_at", "product_cost"),
                 "CANCELLED": (("CANCELLED",), "created_at", "consumed_material_cost"),
                 "ACTIVE": (ACTIVE_STATUSES, "created_at", None)}


def net_revenue(paid, refunded):
    return paid - refunded


def commercial_result(revenue, product_cost, manufacturing_cost):
    return revenue - product_cost - manufacturing_cost


def margin(result, revenue):
    return (result * Decimal("100") / revenue).quantize(CENT, rounding=ROUND_HALF_UP) if revenue > 0 else None


def filters(branch_id=None, date_from=None, date_to=None, search=""):
    branch_id = parse_id(branch_id, "branch_id") if branch_id not in (None, "") else None
    branch = branches.get_branch(branch_id) if branch_id is not None else None
    if branch_id is not None and branch is None:
        raise NotFoundError("Sucursal no encontrada.")
    start = parse_date(date_from, "date_from") if date_from else None
    end = parse_date(date_to, "date_to") if date_to else None
    if start and end and end < start:
        raise ValidationError("El fin del período no puede ser anterior al inicio.")
    try:
        ends_at = cash.day_start(end + timedelta(days=1)) if end else None
    except OverflowError as error:
        raise ValidationError("Fin de período fuera del rango admitido.") from error
    return {"branch_id": branch_id, "branch_name": branch.name if branch else "Todas las sucursales", "date_from": start, "date_to": end, "starts_at": cash.day_start(start) if start else None,
            "ends_at": ends_at, "search": search.strip()}


def _order_query(selected, group):
    if group not in PROFIT_GROUPS:
        raise ValidationError("Grupo de operaciones inválido.")
    statuses, reference, cost_field = PROFIT_GROUPS[group]
    expressions = {
        "net_revenue": net_revenue(F("paid_amount"), F("refunded_amount")),
        "commercial_total": F("subtotal") - F("discount_amount"),
        "recognized_cost": F(cost_field) if cost_field else Value(Decimal("0.00")),
        "result": commercial_result(F("net_revenue"), F("recognized_cost"), F("manufacturing_cost")),
        "maximum_refundable": Greatest(F("net_revenue") - F("consumed_material_cost"), Value(Decimal("0.00"))),
    }
    return profit_reports.order_queryset(selected, statuses, reference, expressions)


def _profit_summary(selected, group):
    values = profit_reports.summarize_orders(_order_query(selected, group))
    values["net_revenue"] = net_revenue(values["paid_amount"], values["refunded_amount"])
    if group == "ACTIVE":
        return {field: values[field] for field in ("count", "commercial_total", "paid_amount", "refunded_amount", "net_revenue")}
    values["result"] = commercial_result(values["net_revenue"], values["recognized_cost"], values["manufacturing_cost"])
    values["profit_margin_percentage"] = margin(values["result"], values["net_revenue"])
    if group == "DELIVERED":
        values.pop("maximum_refundable")
        values.pop("potential_refund_count")
    return values


def profits(**params):
    selected = filters(**params)
    covered = Case(When(order_item__order__status="DELIVERED", order_item__quantity__gt=0, then=F("quantity") * F("unit_cost")),
                   default=Value(Decimal("0.00")), output_field=DecimalField(max_digits=24, decimal_places=2))
    losses = profit_reports.loss_totals(selected, covered)
    losses["not_in_delivered_cost"] = losses["defect_cost"] + losses["loss_cost"] - losses["included_in_delivered_cost"]
    return {"delivered": _profit_summary(selected, "DELIVERED"), "cancelled": _profit_summary(selected, "CANCELLED"),
            "active": _profit_summary(selected, "ACTIVE"), "inventory_losses": losses, "cash_expenses": profit_reports.expense_total(selected)}


def profit_details(group="DELIVERED", page="1", limit="20", sort_by="reference_date", sort_order="desc", **params):
    page, limit = pagination(page, limit, sort_by, sort_order, ("id", "reference_date", "net_revenue", "recognized_cost", "manufacturing_cost", "result"))
    if group == "ACTIVE" and sort_by in ("recognized_cost", "manufacturing_cost", "result"):
        raise ValidationError("Los anticipos activos no se ordenan como utilidades realizadas.")
    items, total = profit_reports.list_orders(_order_query(filters(**params), group), (page - 1) * limit, limit, sort_by, sort_order)
    for order in items:
        order.report_group = group
        order.report_result = None if group == "ACTIVE" else commercial_result(order.net_revenue, order.recognized_cost, order.manufacturing_cost)
        order.report_margin = margin(order.report_result, order.net_revenue) if group != "ACTIVE" else None
    return items, total, page, limit


def inventory_filters(category_id=None, product_id=None, stock_condition=None, movement_type=None, **params):
    selected = filters(**params)
    for name, value, getter in (("category_id", category_id, inventory_reports.get_category), ("product_id", product_id, inventory_reports.get_product)):
        selected[name] = parse_id(value, name) if value not in (None, "") else None
        if selected[name] is not None and getter(selected[name]) is None:
            raise NotFoundError("Producto o categoría no encontrados.")
    if stock_condition not in (None, "", "LOW_STOCK", "NO_STOCK", "AVAILABLE"):
        raise ValidationError("Condición de stock inválida.")
    if movement_type not in (None, "", "ENTRY", "DEFECT", "LOSS", "RESERVE", "RELEASE", "EXIT"):
        raise ValidationError("Tipo de movimiento inválido.")
    selected.update(stock_condition=stock_condition, movement_type=movement_type)
    return selected


def _stock_query(selected):
    low = Q(inventories__available_quantity__lte=F("inventories__minimum_stock"))
    expressions = {"is_low_stock": Case(When(Q(low_branch_count__gt=0) | Q(missing_branch_count__gt=0), then=Value(True)), default=Value(False), output_field=BooleanField())}
    for field in ("available", "reserved", "defective"):
        expressions[field + "_value"] = ExpressionWrapper(F(field + "_quantity") * F("cost"), output_field=DecimalField(max_digits=24, decimal_places=2))
    return inventory_reports.stock_queryset(selected, low, expressions)


def inventory(**params):
    selected = inventory_filters(**params)
    return {"current": inventory_reports.stock_totals(_stock_query(selected)),
            "historical": inventory_reports.movement_totals(inventory_reports.movement_queryset(selected))}


def inventory_details(page="1", limit="20", sort_by="name", sort_order="asc", **params):
    page, limit = pagination(page, limit, sort_by, sort_order, ("name", "available_quantity", "reserved_quantity", "defective_quantity", "minimum_stock"))
    selected = inventory_filters(**params)
    items, total = inventory_reports.list_stock(_stock_query(selected), (page - 1) * limit, limit, sort_by, sort_order)
    for product in items:
        product.report_branch_id = selected["branch_id"]
        product.report_branch_name = selected["branch_name"]
    return items, total, page, limit


def inventory_movements(page="1", limit="20", sort_by="created_at", sort_order="desc", **params):
    page, limit = pagination(page, limit, sort_by, sort_order, ("created_at", "quantity", "movement_type", "total_cost"))
    query = inventory_reports.movement_queryset(inventory_filters(**params))
    items, total = inventory_reports.list_movements(query, (page - 1) * limit, limit, sort_by, sort_order)
    return items, total, page, limit


def financial(branch_id=None, date_from=None, date_to=None):
    selected = filters(branch_id, date_from, date_to)
    values = cash.period_summary(selected["branch_id"], selected["starts_at"], selected["ends_at"])
    closing_difference = F("counted_amount") - cash.expected_cash(F("opening_amount"), cash.cash_movement(F("cash_income"), F("cash_expenses"), F("cash_refunds")))
    closings = financial_reports.closing_totals(selected, closing_difference)
    totals = {field: values[field] for field in (*cash.TOTAL_FIELDS, "net_cash", "net_qr")}
    totals["net_income"] = values["cash_income"] + values["qr_income"] - values["cash_refunds"] - values["qr_refunds"]
    totals["total_net_flow"] = values["net_cash"] + values["net_qr"]
    return {"movements": totals, "closings": closings}


def financial_details(view="movements", branch_id=None, date_from=None, date_to=None, **params):
    selected = filters(branch_id, date_from, date_to)
    common = {"branch_id": selected["branch_id"], "starts_on": date_from, "ends_on": date_to, **params}
    if view == "movements":
        common.pop("has_difference", None)
        if not common.get("sort_by"):
            common["sort_by"] = "created_at"
        return cash.list_movements(**common)
    if view == "closings":
        common.pop("movement_type", None)
        if not common.get("sort_by"):
            common["sort_by"] = "closing_date"
        return cash.list_closings(**common)
    raise ValidationError("Selecciona movimientos o cierres.")


def catalogs(include_categories=False):
    return branches.list_branches(), inventory_reports.list_categories() if include_categories else []
