from flask import Blueprint, current_app, g, jsonify, request

from common.auth.profile import get_user_profile
from ..auth import requires_auth
from ..services import commercial_policies as policy_service
from ..services import identity as identity_service
from .serializers import policy_to_dict

policies_bp = Blueprint("commercial_policies", __name__, url_prefix="/api/commercial-policies")


@policies_bp.get("")
@requires_auth("read:policies")
def get_policy(payload):
    return jsonify(policy_to_dict(policy_service.get_policy()))


@policies_bp.put("")
@requires_auth("update:policies")
def update_policy(payload):
    user_id = identity_service.find_user_id(payload["sub"])
    if user_id is None:
        profile = get_user_profile(payload, g.auth0["token"], current_app.config["AUTH0_DOMAIN"])
        user = identity_service.sync_user(payload["sub"], profile["full_name"], profile["email"])
        user_id = user.id
    policy = policy_service.update_policy(request.get_json(silent=True) or {}, user_id)
    return jsonify(policy_to_dict(policy))
