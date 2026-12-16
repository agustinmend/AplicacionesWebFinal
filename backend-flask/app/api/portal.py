from flask import Blueprint, jsonify, request

from ..auth import requires_auth
from ..services import portal
from .portal_serializers import own_order_to_dict, own_prescription_to_dict, page_to_dict

portal_bp = Blueprint("portal", __name__, url_prefix="/api/me")


@portal_bp.get("/prescriptions")
@requires_auth("read:own-prescriptions")
def list_prescriptions(payload):
    fields = ("date_from", "date_to", "origin", "page", "limit", "sort_by", "sort_order")
    items, total, page, limit = portal.list_prescriptions(payload["sub"], **{field: request.args[field] for field in fields if field in request.args})
    return jsonify(page_to_dict(items, total, page, limit, own_prescription_to_dict))


@portal_bp.get("/prescriptions/<int:prescription_id>")
@requires_auth("read:own-prescriptions")
def get_prescription(prescription_id, payload):
    return jsonify(own_prescription_to_dict(portal.get_prescription(payload["sub"], prescription_id)))


@portal_bp.get("/orders")
@requires_auth("read:own-orders")
def list_orders(payload):
    fields = ("search", "branch_id", "status", "starts_at", "ends_at", "page", "limit", "sort_by", "sort_order")
    items, total, page, limit = portal.list_orders(payload["sub"], **{field: request.args[field] for field in fields if field in request.args})
    return jsonify(page_to_dict(items, total, page, limit, own_order_to_dict))


@portal_bp.get("/orders/<int:order_id>")
@requires_auth("read:own-orders")
def get_order(order_id, payload):
    return jsonify(own_order_to_dict(portal.get_order(payload["sub"], order_id)))


@portal_bp.post("/orders")
@requires_auth("create:own-orders")
def create_order(payload):
    return jsonify(own_order_to_dict(portal.create_order(payload["sub"], request.get_json(silent=True)))), 201
