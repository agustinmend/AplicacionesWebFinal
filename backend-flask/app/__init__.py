from flask import Flask
from flask_cors import CORS

from app.api.errors import register_error_handlers
from app.api.auth import auth_blueprint
from app.api.health import health_blueprint
from app.config import Config
from app.extensions import db
from shared_auth.tokens import jwks_client


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    app.json.sort_keys = app.config["JSON_SORT_KEYS"]
    app.extensions["auth0_jwks"] = jwks_client(app.config["AUTH0_DOMAIN"])
    db.init_app(app)
    CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})
    app.register_blueprint(health_blueprint, url_prefix="/api")
    app.register_blueprint(auth_blueprint, url_prefix="/api/auth")
    register_error_handlers(app)
    return app
