from django.conf import settings
from rest_framework.decorators import api_view
from rest_framework.response import Response

from common.auth.profile import get_user_profile
from core.auth import requires_auth
from core.services import cash, identity
from .serializers import branches_to_list, closing_detail_to_dict, closing_to_dict, expense_to_dict, movement_to_dict, page_to_dict, summary_to_dict


def _user_id(request, payload):
    user_id = identity.find_user_id(payload["sub"])
    if user_id is None:
        profile = get_user_profile(payload, request.auth0["token"], settings.AUTH0_DOMAIN)
        user_id = identity.sync_user(payload["sub"], profile["full_name"], profile["email"]).id
    return user_id


def _query(request, extra=()):
    fields = ("branch_id", "starts_on", "ends_on", "search", "page", "limit", "sort_by", "sort_order", *extra)
    return {field: request.query_params[field] for field in fields if field in request.query_params}


@api_view(["GET"])
@requires_auth("read:cash")
def movements(request, payload):
    items, total, page, limit = cash.list_movements(**_query(request, ("movement_type",)))
    result = page_to_dict([movement_to_dict(item) for item in items], total, page, limit)
    result["branches"] = branches_to_list(cash.list_branches())
    return Response(result)


@api_view(["GET", "POST"])
def expenses(request):
    return create_expense(request) if request.method == "POST" else list_expenses(request)


@requires_auth("read:cash")
def list_expenses(request, payload):
    items, total, page, limit = cash.list_expenses(**_query(request))
    return Response(page_to_dict([expense_to_dict(item) for item in items], total, page, limit))


@requires_auth("create:cash-expenses")
def create_expense(request, payload):
    expense = cash.register_expense(request.data, _user_id(request, payload))
    return Response(expense_to_dict(expense), status=201)


@api_view(["GET"])
@requires_auth("read:cash")
def summary(request, payload):
    return Response(summary_to_dict(*cash.daily_summary(request.query_params.get("branch_id"), request.query_params.get("date"),
        request.query_params.get("opening_amount", "0"), request.query_params.get("counted_amount"))))


@api_view(["GET", "POST"])
def closings(request):
    return create_closing(request) if request.method == "POST" else list_closings(request)


@requires_auth("read:cash")
def list_closings(request, payload):
    items, total, page, limit = cash.list_closings(**_query(request, ("has_difference",)))
    return Response(page_to_dict([closing_to_dict(item) for item in items], total, page, limit))


@requires_auth("create:cash-closings")
def create_closing(request, payload):
    closing = cash.register_closing(request.data, _user_id(request, payload))
    return Response(closing_to_dict(closing), status=201)


@api_view(["GET"])
@requires_auth("read:cash")
def closing_detail(request, closing_id, payload):
    return Response(closing_detail_to_dict(*cash.get_closing(closing_id)))
