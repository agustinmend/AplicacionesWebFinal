from flask import Blueprint, jsonify

from app.services.health import get_health

health_blueprint = Blueprint("health", __name__)


@health_blueprint.get("/health")
def health():
    return jsonify(get_health())
