from functools import wraps

from flask import Blueprint, current_app, g, jsonify, request

from app.services.identity import get_profile
from shared_auth.auth0 import SecurityError, bearer_token, get_validator

auth_blueprint = Blueprint("auth", __name__)


def validator():
    return get_validator(
        current_app.config["AUTH0_DOMAIN"],
        current_app.config["AUTH0_AUDIENCE"],
        current_app.config["AUTH0_ROLES_CLAIM"],
    )


def requires_auth(*permissions):
    def decorate(endpoint):
        @wraps(endpoint)
        def wrapped(*args, **kwargs):
            if not hasattr(g, "auth0"):
                token = bearer_token(request.headers.get("Authorization"))
                g.auth0 = {"token": token, "claims": validator().validate(token)}
            if not set(permissions).issubset(g.auth0["claims"]["permissions"]):
                raise SecurityError("FORBIDDEN")
            return endpoint(*args, **kwargs)
        return wrapped
    return decorate


@auth_blueprint.get("/me")
@requires_auth()
def me():
    return jsonify(get_profile(g.auth0, validator()))
