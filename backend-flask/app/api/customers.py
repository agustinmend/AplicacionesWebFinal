from flask import Blueprint, jsonify, request

from ..auth import requires_auth
from ..services import customers as customer_service
from .serializers import customer_page_to_dict, customer_to_dict

customers_bp = Blueprint("customers", __name__, url_prefix="/api/customers")


@customers_bp.get("")
@requires_auth("read:customers")
def list_customers(payload):
    search = request.args.get("search", "")
    page = request.args.get("page", "1")
    limit = request.args.get("limit", "20")
    sort_by = request.args.get("sort_by", "full_name")
    sort_order = request.args.get("sort_order", "asc")
    customers, total, page, limit = customer_service.list_customers(search, page, limit, sort_by, sort_order)
    return jsonify(customer_page_to_dict(customers, total, page, limit))


@customers_bp.get("/<int:customer_id>")
@requires_auth("read:customers")
def get_customer(customer_id, payload):
    customer = customer_service.get_customer(customer_id)
    return jsonify(customer_to_dict(customer))


@customers_bp.post("")
@requires_auth("create:customers")
def create_customer(payload):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        data = {}
    customer = customer_service.create_customer(data)
    return jsonify(customer_to_dict(customer)), 201


@customers_bp.put("/<int:customer_id>")
@requires_auth("update:customers")
def update_customer(customer_id, payload):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        data = {}
    customer = customer_service.update_customer(customer_id, data)
    return jsonify(customer_to_dict(customer))
