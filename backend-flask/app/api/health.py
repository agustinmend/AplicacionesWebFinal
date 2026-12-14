from flask import Blueprint, jsonify

from app.services.health import check_health
from common.serializers import health_to_dict

health_blueprint = Blueprint("health", __name__)


@health_blueprint.get("/health")
def health():
    check_health()
    return jsonify(health_to_dict("flask"))
