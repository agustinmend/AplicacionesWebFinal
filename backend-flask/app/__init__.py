from flask import Flask
from flask_cors import CORS
from werkzeug.middleware.proxy_fix import ProxyFix

from app.api.error_handlers import register_error_handlers
from app.api.auth import auth_blueprint
from app.api.health import health_blueprint
from app.api.customers import customers_bp
from app.api.products import products_bp
from app.api.product_categories import categories_bp
from app.api.commercial_policies import policies_bp
from app.api.promotions import promotions_bp
from app.api.inventory import inventory_bp
from app.api.prescriptions import prescriptions_bp
from app.api.orders import orders_bp
from app.api.payments import payments_bp
from app.api.catalog import catalog_bp
from app.api.portal import portal_bp
from app.config import Config
from app.cli import associate_demo_customer
from app.extensions import db


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    if app.config["TRUST_PROXY"]:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
    app.json.sort_keys = app.config["JSON_SORT_KEYS"]
    db.init_app(app)
    CORS(app, resources={r"/api/*": {"origins": app.config["CORS_ORIGINS"]}})
    app.register_blueprint(health_blueprint, url_prefix="/api")
    app.register_blueprint(auth_blueprint, url_prefix="/api/auth")
    app.register_blueprint(customers_bp)
    app.register_blueprint(products_bp)
    app.register_blueprint(categories_bp)
    app.register_blueprint(policies_bp)
    app.register_blueprint(promotions_bp)
    app.register_blueprint(inventory_bp)
    app.register_blueprint(prescriptions_bp)
    app.register_blueprint(orders_bp)
    app.register_blueprint(payments_bp)
    app.register_blueprint(catalog_bp)
    app.register_blueprint(portal_bp)
    app.cli.add_command(associate_demo_customer)
    register_error_handlers(app)
    return app
