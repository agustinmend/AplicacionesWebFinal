from flask import Blueprint, jsonify, request

from ..auth import requires_auth
from ..services import payments, refunds
from .serializers import order_summary_to_dict, order_to_dict, payment_page_to_dict, payment_to_dict, refund_summary_to_dict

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


@payments_bp.get("/<int:order_id>/refund-summary")
@requires_auth("create:refunds")
def refund_summary(order_id, payload):
    order, summary = refunds.refund_summary(order_id)
    return jsonify(refund_summary_to_dict(order, summary, include_costs="read:costs" in payload["permissions"]))


@payments_bp.post("/<int:order_id>/refunds")
@requires_auth("create:refunds")
def register_refund(order_id, payload):
    order, refund, summary = refunds.register_refund(order_id, request.get_json(silent=True) or {})
    include_costs = "read:costs" in payload["permissions"]
    return jsonify({"order": order_to_dict(order, include_costs), "refund": payment_to_dict(refund),
                    "refund_summary": refund_summary_to_dict(order, summary, include_costs)}), 201
