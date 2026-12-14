from flask import Blueprint, jsonify, request

from ..auth import requires_auth
from ..services import pricing as pricing_service
from ..services import products as product_service
from .serializers import price_to_dict, product_page_to_dict, product_to_dict

products_bp = Blueprint("products", __name__, url_prefix="/api/products")


def _can_manage(payload):
    return "create:products" in payload["permissions"] or "update:products" in payload["permissions"]


@products_bp.get("")
@requires_auth("read:products")
def list_products(payload):
    products, total, page, limit = product_service.list_products(
        search=request.args.get("search", ""), page=request.args.get("page", "1"), limit=request.args.get("limit", "20"),
        sort_by=request.args.get("sort_by", "name"), sort_order=request.args.get("sort_order", "asc"),
        category_id=request.args.get("category_id"), is_active=request.args.get("is_active"), can_manage=_can_manage(payload),
    )
    return jsonify(product_page_to_dict(products, total, page, limit, include_costs="read:costs" in payload["permissions"]))


@products_bp.get("/<int:product_id>")
@requires_auth("read:products")
def get_product(product_id, payload):
    product = product_service.get_product(product_id, can_manage=_can_manage(payload))
    return jsonify(product_to_dict(product, include_costs="read:costs" in payload["permissions"]))


@products_bp.post("")
@requires_auth("create:products", "update:prices")
def create_product(payload):
    product = product_service.create_product(request.get_json(silent=True) or {})
    return jsonify(product_to_dict(product, include_costs="read:costs" in payload["permissions"])), 201


@products_bp.put("/<int:product_id>")
@requires_auth("update:products")
def update_product(product_id, payload):
    product = product_service.update_product(product_id, request.get_json(silent=True) or {}, can_update_prices="update:prices" in payload["permissions"])
    return jsonify(product_to_dict(product, include_costs="read:costs" in payload["permissions"]))


@products_bp.patch("/<int:product_id>/status")
@requires_auth("update:products")
def update_status(product_id, payload):
    product = product_service.update_status(product_id, request.get_json(silent=True) or {})
    return jsonify(product_to_dict(product, include_costs="read:costs" in payload["permissions"]))


@products_bp.post("/calculate-price")
@requires_auth("update:prices", "read:costs")
def calculate_price(payload):
    return jsonify(price_to_dict(pricing_service.calculate_price(request.get_json(silent=True) or {})))
