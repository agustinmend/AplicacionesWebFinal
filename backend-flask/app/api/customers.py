from flask import Blueprint, jsonify, request

from app.auth import requires_auth
from app.serializers.customers import customer_page_to_dict, customer_to_dict
from app.services import customers as service

customers_blueprint = Blueprint("customers", __name__)


@customers_blueprint.get("")
@requires_auth("read:customers")
def list_customers(payload):
    items, total, page, limit = service.list_customers(request.args.to_dict())
    return jsonify(customer_page_to_dict(items, total, page, limit))


@customers_blueprint.get("/<int:customer_id>")
@requires_auth("read:customers")
def get_customer(customer_id, payload):
    return jsonify(customer_to_dict(service.get_customer(customer_id)))


@customers_blueprint.post("")
@requires_auth("create:customers")
def create_customer(payload):
    customer = service.create_customer(request.get_json())
    return jsonify(customer_to_dict(customer)), 201


@customers_blueprint.put("/<int:customer_id>")
@requires_auth("update:customers")
def update_customer(customer_id, payload):
    customer = service.update_customer(customer_id, request.get_json())
    return jsonify(customer_to_dict(customer))
