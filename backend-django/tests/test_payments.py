from decimal import Decimal

import pytest
from django.db import IntegrityError, connection, transaction

from core.models import Branch, Customer, Order, Payment, User

pytestmark = pytest.mark.django_db


@pytest.fixture
def order():
    customer = Customer.objects.create(full_name="Cliente pagos", phone="70012345")
    user = User.objects.create(auth0_sub="payment-model|user", full_name="Responsable")
    return Order.objects.create(customer=customer, branch=Branch.objects.first(), created_by=user, order_type="DIRECT", origin="IN_STORE", status="REGISTERED", minimum_deposit_percentage=50)


def test_exact_six_fields_and_explicit_schema(order):
    with connection.cursor() as cursor:
        cursor.execute("SELECT column_name FROM information_schema.columns WHERE table_schema='content' AND table_name='payments'")
        assert {row[0] for row in cursor.fetchall()} == {"id", "order_id", "transaction_type", "payment_method", "amount", "created_at"}
        cursor.execute("SET LOCAL search_path TO public")
    payment = Payment.objects.create(order=order, transaction_type="PAYMENT", payment_method="QR", amount=Decimal("12.50"))
    payment.refresh_from_db()
    assert payment.amount == Decimal("12.50") and payment.created_at.tzinfo is not None
    assert str(payment) == f"PAYMENT 12.50 - Pedido {order.id}"


@pytest.mark.parametrize("field,value", [("transaction_type", "OTHER"), ("payment_method", "OTHER"), ("amount", Decimal("0")), ("amount", Decimal("-1"))])
def test_payment_constraints(order, field, value):
    values = {"order": order, "transaction_type": "PAYMENT", "payment_method": "CASH", "amount": Decimal("10")}
    with pytest.raises(IntegrityError), transaction.atomic():
        Payment.objects.create(**{**values, field: value})


def test_refund_is_prepared_in_schema_and_index_exists(order):
    Payment.objects.create(order=order, transaction_type="REFUND", payment_method="CASH", amount=Decimal("5"))
    with connection.cursor() as cursor:
        cursor.execute("SELECT indexname FROM pg_indexes WHERE schemaname='content' AND tablename='payments'")
        assert "payments_order_date" in {row[0] for row in cursor.fetchall()}
