from flask import Blueprint, jsonify, request

from ..auth import requires_auth
from ..services import payments
from .serializers import order_summary_to_dict, payment_page_to_dict, payment_to_dict

payments_bp = Blueprint("payments", __name__, url_prefix="/api/orders")


@payments_bp.get("/<int:order_id>/payments")
@requires_auth("read:payments")
def list_payments(order_id, payload):
    order, items, total, page, limit = payments.list_payments(order_id, request.args.get("page", "1"), request.args.get("limit", "20"))
    return jsonify(payment_page_to_dict(order, items, total, page, limit, include_costs="read:costs" in payload["permissions"]))


@payments_bp.post("/<int:order_id>/payments")
@requires_auth("create:payments")
def register_payments(order_id, payload):
    order, created = payments.register_payments(order_id, request.get_json(silent=True) or {})
    return jsonify({"order": order_summary_to_dict(order, include_costs="read:costs" in payload["permissions"]),
                    "payments": [payment_to_dict(payment) for payment in created]}), 201
