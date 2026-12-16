from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import patch

import pytest
from django.db import connection, connections
from django.test import Client, override_settings
from sqlalchemy import URL

from app import create_app
from app.extensions import db
from core.models import Branch, CommercialPolicy, Customer, Inventory, InventoryMovement, Order, OrderItem, Payment, Prescription, Product, ProductCategory, Promotion, User
from app.services.promotion_rules import calculate_promotion_discount
from test_support.auth import AUDIENCE, DOMAIN, ROLES_CLAIM

pytestmark = pytest.mark.django_db(transaction=True)


def test_same_access_token_and_users_table_in_both_backends(auth_jwks, token_factory, claims):
    database = connection.settings_dict
    flask = create_app({
        "TESTING": True,
        "AUTH0_DOMAIN": DOMAIN, "AUTH0_AUDIENCE": AUDIENCE, "AUTH0_ROLES_CLAIM": ROLES_CLAIM,
        "SQLALCHEMY_DATABASE_URI": URL.create(
            "postgresql+psycopg", username=database["USER"], password=database["PASSWORD"],
            host=database["HOST"], port=int(database["PORT"]), database=database["NAME"],
        ),
    })
    token = token_factory(permissions=["read:customers", "create:customers", "update:customers", "read:products", "create:products", "update:products", "update:prices", "read:costs", "read:policies", "update:policies", "read:promotions", "create:promotions", "update:promotions", "read:inventory", "create:inventory-movements", "update:inventory", "read:prescriptions", "create:prescriptions", "read:orders", "create:orders", "update:orders", "apply:discounts", "read:payments", "create:payments", "manufacture:orders", "deliver:orders"])
    with override_settings(AUTH0_DOMAIN=DOMAIN, AUTH0_AUDIENCE=AUDIENCE, AUTH0_ROLES_CLAIM=ROLES_CLAIM):
        first = flask.test_client().get("/api/auth/me", headers={"Authorization": "Bearer " + token})
        second = Client().get("/api/auth/me", HTTP_AUTHORIZATION="Bearer " + token)
        assert first.status_code == second.status_code == 200
        assert first.json == second.json()
        assert User.objects.filter(auth0_sub=claims["sub"]).count() == 1

        client = flask.test_client()
        headers = {"Authorization": "Bearer " + token}
        created = client.post("/api/customers", headers=headers, json={"full_name": "Cliente compartido", "phone": "70012345"})
        assert created.status_code == 201
        customer = Customer.objects.get(pk=created.json["id"])
        created_at = customer.created_at
        assert customer.full_name == created.json["full_name"]
        assert customer.user_id is None
        assert client.get(f"/api/customers/{customer.pk}", headers=headers).json == created.json
        updated = client.put(f"/api/customers/{customer.pk}", headers=headers, json={"full_name": "Cliente actualizado", "phone": "70054321"})
        assert updated.status_code == 200
        customer.refresh_from_db()
        assert customer.full_name == updated.json["full_name"]
        assert customer.created_at == created_at

        category = ProductCategory.objects.get(name="Monturas")
        created_product = client.post("/api/products", headers=headers, json={
            "category_id": category.pk, "name": "Producto compartido", "cost": "200", "sale_price": "260", "tracks_stock": True,
        })
        assert created_product.status_code == 201
        product = Product.objects.get(pk=created_product.json["id"])
        assert product.cost == Decimal("200.00")
        assert product.category_id == category.pk
        updated_product = client.put(f"/api/products/{product.pk}", headers=headers, json={"sale_price": "150"})
        assert updated_product.status_code == 200
        product.refresh_from_db()
        assert product.sale_price == Decimal("150.00")
        assert client.patch(f"/api/products/{product.pk}/status", headers=headers, json={"is_active": False}).status_code == 200
        product.refresh_from_db()
        assert product.is_active is False

        updated_policy = client.put("/api/commercial-policies", headers=headers, json={
            "default_markup_percentage": "40", "receptionist_sale_limit": "1000",
            "receptionist_max_discount": "20", "minimum_deposit_percentage": "50",
        })
        assert updated_policy.status_code == 200
        policy = CommercialPolicy.objects.get(pk=1)
        assert policy.default_markup_percentage == Decimal("40.00")
        assert policy.updated_by_id == first.json["id"]
        calculation = client.post("/api/products/calculate-price", headers=headers, json={"cost": "200", "mode": "percentage"})
        assert calculation.json["suggested_price"] == "280.00"
        product.refresh_from_db()
        assert product.sale_price == Decimal("150.00")

        moment = datetime(2026, 12, 20, 12, tzinfo=timezone.utc)
        with patch("app.services.promotion_rules.current_time", return_value=moment):
            created_promotion = client.post("/api/promotions", headers=headers, json={
                "name": "Promoción compartida", "discount_type": "FIXED", "discount_value": "150",
                "starts_at": moment.isoformat(), "ends_at": (moment + timedelta(days=1)).isoformat(),
            })
            assert created_promotion.status_code == 201
            promotion = Promotion.objects.get(pk=created_promotion.json["id"])
            assert promotion.created_by_id == first.json["id"]
            assert promotion.discount_value == Decimal("150.00")
            assert calculate_promotion_discount(promotion, Decimal("100"), moment) == Decimal("100.00")
            updated_promotion = client.put(f"/api/promotions/{promotion.pk}", headers=headers, json={"discount_type": "PERCENTAGE", "discount_value": "10"})
            assert updated_promotion.status_code == 200
            promotion.refresh_from_db()
            assert calculate_promotion_discount(promotion, Decimal("500"), moment) == Decimal("50.00")
            assert client.patch(f"/api/promotions/{promotion.pk}/status", headers=headers, json={"is_active": False}).status_code == 200
            promotion.refresh_from_db()
            assert promotion.is_active is False

        branch = Branch.objects.create(name="Sucursal compartida", address="Datos de prueba")
        entry = client.post("/api/inventory/entries", headers=headers, json={"product_id": product.pk, "branch_id": branch.pk, "quantity": 20, "defective_quantity": 3, "unit_cost": "45"})
        assert entry.status_code == 201, entry.json
        stock = Inventory.objects.get(pk=entry.json["inventory"]["id"])
        assert stock.available_quantity == 17 and stock.defective_quantity == 3
        assert InventoryMovement.objects.filter(inventory=stock).count() == 2
        adjustment = client.post("/api/inventory/adjustments", headers=headers, json={"product_id": product.pk, "branch_id": branch.pk, "movement_type": "LOSS", "quantity": 2, "reason": "Pérdida compartida"})
        assert adjustment.status_code == 201
        stock.refresh_from_db()
        assert stock.available_quantity == 15
        assert InventoryMovement.objects.get(inventory=stock, movement_type="LOSS").unit_cost == Decimal("200")

        for origin, professional in [("INTERNAL", None), ("EXTERNAL", "Profesional externo")]:
            registered = client.post("/api/prescriptions", headers=headers, json={
                "customer_id": customer.pk, "branch_id": branch.pk, "origin": origin,
                "external_professional": professional, "prescribed_at": "2026-12-15",
                "right_sphere": "-1.50", "left_sphere": "0", "right_axis": 0,
            })
            assert registered.status_code == 201, registered.json
            prescription = Prescription.objects.get(pk=registered.json["id"])
            assert prescription.customer_id == customer.pk
            assert prescription.branch_id == branch.pk
            assert prescription.registered_by_id == first.json["id"]
            assert prescription.right_sphere == Decimal("-1.50")
            assert prescription.left_sphere == Decimal("0.00")
            assert prescription.right_axis == 0 and prescription.left_axis is None
            assert prescription.origin == origin and prescription.external_professional == professional
            assert client.get(f"/api/prescriptions/{prescription.pk}", headers=headers).json == registered.json
        assert Prescription.objects.filter(customer=customer).count() == 2

        Product.objects.filter(pk=product.pk).update(is_active=True, requires_prescription=True, requires_manufacturing=True)
        order_data = {"customer_id": customer.pk, "branch_id": branch.pk,
                      "items": [{"product_id": product.pk, "quantity": 2, "prescription_id": prescription.pk}],
                      "discount": {"mode": "NEGOTIATED", "amount": "20", "reason": "Acuerdo compartido"}}
        registered_order = client.post("/api/orders", headers=headers, json=order_data)
        assert registered_order.status_code == 201, registered_order.json
        commercial_order = Order.objects.get(pk=registered_order.json["id"])
        item = OrderItem.objects.get(order=commercial_order)
        assert commercial_order.order_type == "CUSTOM" and commercial_order.status == "REGISTERED"
        assert commercial_order.created_by_id == commercial_order.discount_applied_by_id == first.json["id"]
        assert item.unit_price == Decimal("150") and item.unit_cost == Decimal("200")
        assert registered_order.json["total"] == "280.00" and registered_order.json["minimum_deposit"] == "140.00"
        assert InventoryMovement.objects.get(order_item=item, movement_type="RESERVE").quantity == 2
        Product.objects.filter(pk=product.pk).update(sale_price=900)
        order_data["items"][0].update(id=item.pk, quantity=1)
        changed_order = client.put(f"/api/orders/{commercial_order.pk}", headers=headers, json=order_data)
        assert changed_order.status_code == 200 and changed_order.json["total"] == "130.00", changed_order.json
        item.refresh_from_db()
        stock.refresh_from_db()
        assert item.unit_price == Decimal("150") and item.quantity == 1
        assert stock.available_quantity == 14 and stock.reserved_quantity == 1
        assert InventoryMovement.objects.get(order_item=item, movement_type="RELEASE").quantity == 1

        payment_path = f"/api/orders/{commercial_order.pk}/payments"
        mixed = client.post(payment_path, headers=headers, json={"payments": [{"payment_method": "CASH", "amount": "30"}, {"payment_method": "QR", "amount": "35"}]})
        assert mixed.status_code == 201 and mixed.json["order"]["status"] == "CONFIRMED", mixed.json
        assert Payment.objects.filter(order=commercial_order).count() == 2
        started = client.post(f"/api/orders/{commercial_order.pk}/manufacturing/start", headers=headers, json={"manufacturing_cost": "50", "consumptions": [{"order_item_id": item.pk, "quantity": 1}]})
        assert started.status_code == 200 and started.json["status"] == "IN_MANUFACTURING", started.json
        ready = client.post(f"/api/orders/{commercial_order.pk}/manufacturing/complete", headers=headers, json={"manufacturing_cost": "80"})
        assert ready.status_code == 200 and ready.json["status"] == "READY", ready.json
        assert client.post(f"/api/orders/{commercial_order.pk}/deliver", headers=headers, json={}).status_code == 422
        assert client.post(payment_path, headers=headers, json={"payments": [{"payment_method": "QR", "amount": "65"}]}).status_code == 201
        delivered = client.post(f"/api/orders/{commercial_order.pk}/deliver", headers=headers, json={})
        assert delivered.status_code == 200 and delivered.json["status"] == "DELIVERED", delivered.json
        commercial_order.refresh_from_db()
        stock.refresh_from_db()
        assert commercial_order.manufacturing_cost == Decimal("80") and commercial_order.delivered_at is not None
        assert stock.available_quantity == 14 and stock.reserved_quantity == 0
        assert InventoryMovement.objects.filter(order_item=item, movement_type="EXIT").count() == 1
        assert sum(row.amount for row in Payment.objects.filter(order=commercial_order)) == Decimal("130")

        def synchronize(index):
            try:
                if index % 2:
                    response = flask.test_client().get("/api/auth/me", headers={"Authorization": "Bearer " + token})
                    assert response.status_code == 200
                    return response.json["id"]
                response = Client().get("/api/auth/me", HTTP_AUTHORIZATION="Bearer " + token)
                assert response.status_code == 200
                return response.json()["id"]
            finally:
                connections.close_all()

        with ThreadPoolExecutor(max_workers=4) as pool:
            assert set(pool.map(synchronize, range(8))) == {first.json["id"]}
        assert User.objects.filter(auth0_sub=claims["sub"]).count() == 1
    with flask.app_context():
        db.engine.dispose()
