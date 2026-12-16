from flask import Blueprint, current_app, g, jsonify, request

from common.auth.profile import get_user_profile
from ..auth import requires_auth
from ..services import identity, orders
from ..services import cancellations, deliveries, manufacturing
from .serializers import cancellation_preview_to_dict, customer_prescription_page_to_dict, order_page_to_dict, order_to_dict, refund_summary_to_dict

orders_bp = Blueprint("orders", __name__, url_prefix="/api/orders")


@orders_bp.get("")
@requires_auth("read:orders")
def list_orders(payload):
    fields = ("search", "customer_id", "branch_id", "status", "order_type", "origin", "starts_at", "ends_at", "page", "limit", "sort_by", "sort_order")
    items, total, page, limit = orders.list_orders(**{field: request.args[field] for field in fields if field in request.args})
    return jsonify(order_page_to_dict(items, total, page, limit, include_costs="read:costs" in payload["permissions"]))


@orders_bp.get("/<int:order_id>")
@requires_auth("read:orders")
def get_order(order_id, payload):
    return jsonify(order_to_dict(orders.get_order(order_id), include_costs="read:costs" in payload["permissions"]))


@orders_bp.post("")
@requires_auth("create:orders")
def create_order(payload):
    data = request.get_json(silent=True) or {}
    authority = _discount_authority(data, payload)
    order = orders.create_order(data, _user_id(payload), authority)
    return jsonify(order_to_dict(order, include_costs="read:costs" in payload["permissions"])), 201


@orders_bp.put("/<int:order_id>")
@requires_auth("update:orders")
def update_order(order_id, payload):
    data = request.get_json(silent=True) or {}
    authority = _discount_authority(data, payload)
    order = orders.update_order(order_id, data, _user_id(payload), authority)
    return jsonify(order_to_dict(order, include_costs="read:costs" in payload["permissions"]))


@orders_bp.post("/quote")
@requires_auth()
def quote_order(payload):
    data = request.get_json(silent=True) or {}
    if isinstance(data, dict) and data.get("order_id") is not None:
        _editing_permission()
    else:
        _creating_permission()
    authority = _discount_authority(data, payload)
    return jsonify(order_to_dict(orders.quote_order(data, _user_id(payload), authority), include_costs="read:costs" in payload["permissions"]))


@orders_bp.get("/customer-prescriptions")
@requires_auth()
def customer_prescriptions(payload):
    if "create:orders" in payload["permissions"]:
        _creating_permission()
    elif "review:orders" in payload["permissions"]:
        _review_permission()
    else:
        _editing_permission()
    items, total, page, limit = orders.list_customer_prescriptions(request.args.get("customer_id"), request.args.get("page", "1"), request.args.get("limit", "20"))
    return jsonify(customer_prescription_page_to_dict(items, total, page, limit))


@orders_bp.post("/<int:order_id>/accept")
@requires_auth("review:orders")
def accept_request(order_id, payload):
    data = request.get_json(silent=True) if request.data else {}
    authority = _discount_authority(data, payload)
    order = orders.accept_request(order_id, data, _user_id(payload), authority)
    return jsonify(order_to_dict(order, include_costs="read:costs" in payload["permissions"]))


@orders_bp.post("/<int:order_id>/reject")
@requires_auth("review:orders")
def reject_request(order_id, payload):
    order = orders.reject_request(order_id, request.get_json(silent=True) if request.data else {})
    return jsonify(order_to_dict(order, include_costs="read:costs" in payload["permissions"]))


@orders_bp.post("/<int:order_id>/review-quote")
@requires_auth("review:orders")
def review_quote(order_id, payload):
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        from ..services.errors import ValidationError
        raise ValidationError("Envía los datos de la revisión comercial.")
    authority = _discount_authority(data, payload)
    order = orders.quote_order({**data, "order_id": order_id}, _user_id(payload), authority, review=True)
    return jsonify(order_to_dict(order, include_costs="read:costs" in payload["permissions"]))


@requires_auth("review:orders")
def _review_permission(payload):
    return True


@orders_bp.post("/<int:order_id>/manufacturing/start")
@requires_auth("manufacture:orders")
def start_manufacturing(order_id, payload):
    order = manufacturing.start_manufacturing(order_id, request.get_json(silent=True) or {}, _user_id(payload))
    return jsonify(order_to_dict(order, include_costs="read:costs" in payload["permissions"]))


@orders_bp.post("/<int:order_id>/manufacturing/complete")
@requires_auth("manufacture:orders")
def complete_manufacturing(order_id, payload):
    order = manufacturing.complete_manufacturing(order_id, request.get_json(silent=True) or {})
    return jsonify(order_to_dict(order, include_costs="read:costs" in payload["permissions"]))


@orders_bp.post("/<int:order_id>/deliver")
@requires_auth("deliver:orders")
def deliver_order(order_id, payload):
    order = deliveries.deliver_order(order_id, request.get_json(silent=True) or {}, _user_id(payload))
    return jsonify(order_to_dict(order, include_costs="read:costs" in payload["permissions"]))


@requires_auth("create:orders")
def _creating_permission(payload):
    return True


@orders_bp.get("/<int:order_id>/cancellation-preview")
@requires_auth("cancel:orders")
def cancellation_preview(order_id, payload):
    order, summary, states = cancellations.cancellation_preview(order_id)
    return jsonify(cancellation_preview_to_dict(order, summary, states, include_costs="read:costs" in payload["permissions"]))


@orders_bp.post("/<int:order_id>/cancel")
@requires_auth("cancel:orders")
def cancel_order(order_id, payload):
    data = request.get_json(silent=True) if request.data else {}
    order, summary = cancellations.cancel_order(order_id, data, _user_id(payload))
    include_costs = "read:costs" in payload["permissions"]
    return jsonify({"order": order_to_dict(order, include_costs), "refund_summary": refund_summary_to_dict(order, summary, include_costs)})


@requires_auth("update:orders")
def _editing_permission(payload):
    return True


@requires_auth("apply:discounts")
def _standard_discount(payload):
    return "STANDARD"


@requires_auth("apply:special-discounts")
def _special_discount(payload):
    return "SPECIAL"


def _discount_authority(data, payload):
    discount = data.get("discount") if isinstance(data, dict) else None
    mode = discount.get("mode") if isinstance(discount, dict) else None
    if mode == "PROMOTION":
        return _standard_discount()
    if mode == "NEGOTIATED":
        return _special_discount() if "apply:special-discounts" in payload["permissions"] else _standard_discount()
    return None


def _user_id(payload):
    user_id = identity.find_user_id(payload["sub"])
    if user_id is None:
        profile = get_user_profile(payload, g.auth0["token"], current_app.config["AUTH0_DOMAIN"])
        user_id = identity.sync_user(payload["sub"], profile["full_name"], profile["email"]).id
    return user_id
