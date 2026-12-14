from flask import Blueprint, current_app, g, jsonify

from app.auth import requires_auth
from app.services.identity import sync_user
from shared_auth.profile import get_user_profile

auth_blueprint = Blueprint("auth", __name__)


@auth_blueprint.get("/me")
@requires_auth()
def me(payload):
    profile = get_user_profile(payload, g.auth0["token"], current_app.config["AUTH0_DOMAIN"])
    user = sync_user(payload["sub"], profile["full_name"], profile["email"])
    return jsonify({
        **user,
        "roles": payload[current_app.config["AUTH0_ROLES_CLAIM"]],
        "permissions": payload["permissions"],
    })
