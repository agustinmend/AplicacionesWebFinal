from flask import Blueprint, current_app, g, jsonify, request

from common.auth.profile import get_user_profile
from ..auth import requires_auth
from ..services import identity as identity_service
from ..services import promotion_rules
from ..services import promotions as promotion_service
from .serializers import promotion_page_to_dict, promotion_to_dict

promotions_bp = Blueprint("promotions", __name__, url_prefix="/api/promotions")


def _only_current(payload):
    return "create:promotions" not in payload["permissions"] and "update:promotions" not in payload["permissions"]


@promotions_bp.get("")
@requires_auth("read:promotions")
def list_promotions(payload):
    current_at = promotion_rules.current_time()
    promotions, total, page, limit = promotion_service.list_promotions(
        search=request.args.get("search", ""), page=request.args.get("page", "1"), limit=request.args.get("limit", "20"),
        sort_by=request.args.get("sort_by", "name"), sort_order=request.args.get("sort_order", "asc"),
        discount_type=request.args.get("discount_type"), is_active=request.args.get("is_active"), is_current=request.args.get("is_current"),
        only_current=_only_current(payload), current_at=current_at,
    )
    return jsonify(promotion_page_to_dict(promotions, total, page, limit, current_at))


@promotions_bp.get("/<int:promotion_id>")
@requires_auth("read:promotions")
def get_promotion(promotion_id, payload):
    current_at = promotion_rules.current_time()
    promotion = promotion_service.get_promotion(promotion_id, only_current=_only_current(payload), current_at=current_at)
    return jsonify(promotion_to_dict(promotion, current_at))


@promotions_bp.post("")
@requires_auth("create:promotions")
def create_promotion(payload):
    user_id = identity_service.find_user_id(payload["sub"])
    if user_id is None:
        profile = get_user_profile(payload, g.auth0["token"], current_app.config["AUTH0_DOMAIN"])
        user = identity_service.sync_user(payload["sub"], profile["full_name"], profile["email"])
        user_id = user.id
    promotion = promotion_service.create_promotion(request.get_json(silent=True) or {}, user_id)
    return jsonify(promotion_to_dict(promotion, promotion_rules.current_time())), 201


@promotions_bp.put("/<int:promotion_id>")
@requires_auth("update:promotions")
def update_promotion(promotion_id, payload):
    promotion = promotion_service.update_promotion(promotion_id, request.get_json(silent=True) or {})
    return jsonify(promotion_to_dict(promotion, promotion_rules.current_time()))


@promotions_bp.patch("/<int:promotion_id>/status")
@requires_auth("update:promotions")
def update_status(promotion_id, payload):
    promotion = promotion_service.update_status(promotion_id, request.get_json(silent=True) or {})
    return jsonify(promotion_to_dict(promotion, promotion_rules.current_time()))
