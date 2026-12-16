from flask import Blueprint, current_app, g, jsonify

from app.auth import requires_auth
from app.services.identity import sync_user
from common.auth.profile import get_user_profile
from common.serializers import profile_to_dict

auth_blueprint = Blueprint("auth", __name__)


@auth_blueprint.get("/me")
@requires_auth()
def me(payload):
    profile = get_user_profile(payload, g.auth0["token"], current_app.config["AUTH0_DOMAIN"])
    user = sync_user(payload["sub"], profile["full_name"], profile["email"])
    return jsonify(profile_to_dict(user, payload, current_app.config["AUTH0_ROLES_CLAIM"]))
