from flask import Blueprint, jsonify, request

from ..services import catalog
from .portal_serializers import catalog_product_to_dict, page_to_dict, public_promotion_to_dict
from .serializers import branch_to_dict

catalog_bp = Blueprint("catalog", __name__, url_prefix="/api/catalog")


@catalog_bp.get("/products")
def list_products():
    fields = ("search", "category_id", "branch_id", "brand", "material", "color", "size", "page", "limit", "sort_by", "sort_order")
    items, total, page, limit = catalog.list_products(**{field: request.args[field] for field in fields if field in request.args})
    return jsonify(page_to_dict(items, total, page, limit, catalog_product_to_dict))


@catalog_bp.get("/products/<int:product_id>")
def get_product(product_id):
    return jsonify(catalog_product_to_dict(catalog.get_product(product_id, request.args.get("branch_id"))))


@catalog_bp.get("/categories")
def categories():
    return jsonify([{"id": category.id, "name": category.name} for category in catalog.list_categories()])


@catalog_bp.get("/branches")
def branches():
    return jsonify([branch_to_dict(branch) for branch in catalog.list_branches()])


@catalog_bp.get("/promotions")
def promotions():
    fields = ("search", "page", "limit", "sort_by", "sort_order")
    items, total, page, limit = catalog.list_promotions(**{field: request.args[field] for field in fields if field in request.args})
    return jsonify(page_to_dict(items, total, page, limit, public_promotion_to_dict))
