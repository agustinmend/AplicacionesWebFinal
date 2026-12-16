from flask import Blueprint, current_app, g, jsonify, request

from common.auth.profile import get_user_profile
from ..auth import requires_auth
from ..services import identity as identity_service
from ..services import prescriptions as prescription_service
from .serializers import prescription_page_to_dict, prescription_to_dict

prescriptions_bp = Blueprint("prescriptions", __name__, url_prefix="/api/prescriptions")


@prescriptions_bp.get("")
@requires_auth("read:prescriptions")
def list_prescriptions(payload):
    items, total, page, limit = prescription_service.list_prescriptions(
        customer_id=request.args.get("customer_id"), branch_id=request.args.get("branch_id"), origin=request.args.get("origin"),
        date_from=request.args.get("date_from"), date_to=request.args.get("date_to"), search=request.args.get("search", ""),
        page=request.args.get("page", "1"), limit=request.args.get("limit", "20"),
        sort_by=request.args.get("sort_by", "prescribed_at"), sort_order=request.args.get("sort_order", "desc"),
    )
    return jsonify(prescription_page_to_dict(items, total, page, limit))


@prescriptions_bp.get("/<int:prescription_id>")
@requires_auth("read:prescriptions")
def get_prescription(prescription_id, payload):
    return jsonify(prescription_to_dict(prescription_service.get_prescription(prescription_id)))


@prescriptions_bp.post("")
@requires_auth("create:prescriptions")
def create_prescription(payload):
    user_id = identity_service.find_user_id(payload["sub"])
    if user_id is None:
        profile = get_user_profile(payload, g.auth0["token"], current_app.config["AUTH0_DOMAIN"])
        user = identity_service.sync_user(payload["sub"], profile["full_name"], profile["email"])
        user_id = user.id
    prescription = prescription_service.create_prescription(request.get_json(silent=True) or {}, user_id)
    return jsonify(prescription_to_dict(prescription)), 201
