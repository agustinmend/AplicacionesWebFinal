from rest_framework.decorators import api_view
from rest_framework.response import Response

from core.auth import requires_auth
from core.services import cash, reports
from .serializers import branches_to_list, closing_detail_to_dict, closing_to_dict, movement_to_dict, page_to_dict
from .report_serializers import inventory_stock_to_dict, report_movement_to_dict, report_order_to_dict, report_values_to_dict


def _filters(request, extra=()):
    fields = ("branch_id", "date_from", "date_to", *extra)
    return {field: request.query_params[field] for field in fields if field in request.query_params}


def _catalogs(include_categories=False):
    branches, categories = reports.catalogs(include_categories)
    return {"branches": branches_to_list(branches), **({"categories": [{"id": category.id, "name": category.name} for category in categories]} if include_categories else {})}


DETAIL_FIELDS = ("search", "page", "limit", "sort_by", "sort_order")
INVENTORY_FIELDS = ("search", "category_id", "product_id", "stock_condition", "movement_type")


@api_view(["GET"])
@requires_auth("read:profits")
def profits(request, payload):
    return Response({**report_values_to_dict(reports.profits(**_filters(request, ("search",)))), **_catalogs()})


@api_view(["GET"])
@requires_auth("read:profits")
def profit_details(request, payload):
    items, total, page, limit = reports.profit_details(**_filters(request, (*DETAIL_FIELDS, "group")))
    return Response(page_to_dict([report_order_to_dict(item) for item in items], total, page, limit))


@api_view(["GET"])
@requires_auth("read:inventory-report")
def inventory(request, payload):
    return Response({**report_values_to_dict(reports.inventory(**_filters(request, INVENTORY_FIELDS))), **_catalogs(True)})


@api_view(["GET"])
@requires_auth("read:inventory-report")
def inventory_details(request, payload):
    items, total, page, limit = reports.inventory_details(**_filters(request, (*DETAIL_FIELDS, "category_id", "product_id", "stock_condition", "movement_type")))
    return Response(page_to_dict([inventory_stock_to_dict(item) for item in items], total, page, limit))


@api_view(["GET"])
@requires_auth("read:inventory-report")
def inventory_movements(request, payload):
    items, total, page, limit = reports.inventory_movements(**_filters(request, (*DETAIL_FIELDS, "category_id", "product_id", "stock_condition", "movement_type")))
    return Response(page_to_dict([report_movement_to_dict(item) for item in items], total, page, limit))


@api_view(["GET"])
@requires_auth("read:financial-report")
def financial(request, payload):
    return Response({**report_values_to_dict(reports.financial(**_filters(request))), **_catalogs()})


@api_view(["GET"])
@requires_auth("read:financial-report")
def financial_details(request, payload):
    items, total, page, limit = reports.financial_details(**_filters(request, (*DETAIL_FIELDS, "view", "movement_type", "has_difference")))
    serializer = closing_to_dict if request.query_params.get("view") == "closings" else movement_to_dict
    return Response(page_to_dict([serializer(item) for item in items], total, page, limit))


@api_view(["GET"])
@requires_auth("read:financial-report")
def financial_closing(request, closing_id, payload):
    return Response(closing_detail_to_dict(*cash.get_closing(closing_id)))
