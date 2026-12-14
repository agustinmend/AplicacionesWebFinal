from flask import Blueprint, jsonify

from ..auth import requires_auth
from ..services import product_categories as category_service
from .serializers import categories_to_list

categories_bp = Blueprint("product_categories", __name__, url_prefix="/api/product-categories")


@categories_bp.get("")
@requires_auth("read:products")
def list_categories(payload):
    return jsonify(categories_to_list(category_service.list_categories()))
