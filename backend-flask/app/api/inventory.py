from flask import Blueprint, current_app, g, jsonify, request

from common.auth.profile import get_user_profile
from ..auth import requires_auth
from ..services import identity as identity_service
from ..services import inventory as inventory_service
from .serializers import branch_to_dict, inventory_operation_to_dict, inventory_page_to_dict, inventory_to_dict, movement_page_to_dict

inventory_bp = Blueprint("inventory", __name__, url_prefix="/api")


def _only_active(payload):
    return "create:inventory-movements" not in payload["permissions"] and "update:inventory" not in payload["permissions"]


def _current_user_id(payload):
    user_id = identity_service.find_user_id(payload["sub"])
    if user_id is None:
        profile = get_user_profile(payload, g.auth0["token"], current_app.config["AUTH0_DOMAIN"])
        user = identity_service.sync_user(payload["sub"], profile["full_name"], profile["email"])
        user_id = user.id
    return user_id


@inventory_bp.get("/branches")
@requires_auth("read:inventory")
def list_branches(payload):
    return jsonify([branch_to_dict(branch) for branch in inventory_service.list_branches()])


@inventory_bp.get("/inventory")
@requires_auth("read:inventory")
def list_inventory(payload):
    items, total, page, limit = inventory_service.list_inventory(
        search=request.args.get("search", ""), page=request.args.get("page", "1"), limit=request.args.get("limit", "20"),
        sort_by=request.args.get("sort_by", "product_name"), sort_order=request.args.get("sort_order", "asc"),
        branch_id=request.args.get("branch_id"), category_id=request.args.get("category_id"), low_stock=request.args.get("low_stock"),
        only_active=_only_active(payload),
    )
    return jsonify(inventory_page_to_dict(items, total, page, limit))


@inventory_bp.get("/inventory/<int:inventory_id>")
@requires_auth("read:inventory")
def get_inventory(inventory_id, payload):
    return jsonify(inventory_to_dict(inventory_service.get_inventory(inventory_id, only_active=_only_active(payload))))


@inventory_bp.get("/inventory/movements")
@requires_auth("create:inventory-movements")
def list_movements(payload):
    items, total, page, limit = inventory_service.list_movements(
        product_id=request.args.get("product_id"), branch_id=request.args.get("branch_id"), movement_type=request.args.get("movement_type"),
        starts_at=request.args.get("starts_at"), ends_at=request.args.get("ends_at"),
        page=request.args.get("page", "1"), limit=request.args.get("limit", "20"),
        sort_by=request.args.get("sort_by", "created_at"), sort_order=request.args.get("sort_order", "desc"),
    )
    return jsonify(movement_page_to_dict(items, total, page, limit, include_costs="read:costs" in payload["permissions"]))


@inventory_bp.post("/inventory/entries")
@requires_auth("create:inventory-movements")
def register_entry(payload):
    inventory, movements = inventory_service.register_entry(request.get_json(silent=True) or {}, _current_user_id(payload))
    return jsonify(inventory_operation_to_dict(inventory, movements, include_costs="read:costs" in payload["permissions"])), 201


@inventory_bp.post("/inventory/adjustments")
@requires_auth("create:inventory-movements")
def register_adjustment(payload):
    inventory, movements = inventory_service.register_adjustment(request.get_json(silent=True) or {}, _current_user_id(payload))
    return jsonify(inventory_operation_to_dict(inventory, movements, include_costs="read:costs" in payload["permissions"])), 201


@inventory_bp.put("/inventory/minimum-stock")
@requires_auth("update:inventory")
def configure_minimum(payload):
    return jsonify(inventory_to_dict(inventory_service.configure_minimum_stock(request.get_json(silent=True) or {})))
