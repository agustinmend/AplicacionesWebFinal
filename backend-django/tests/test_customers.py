import pytest
from django.db import IntegrityError, connection, transaction

from core.models import Customer, User

pytestmark = pytest.mark.django_db


def test_customer_table_columns_types_and_defaults():
    with connection.cursor() as cursor:
        cursor.execute("SELECT column_name, data_type, is_nullable FROM information_schema.columns WHERE table_schema = 'content' AND table_name = 'customers'")
        columns = {name: (kind, nullable) for name, kind, nullable in cursor.fetchall()}
    assert columns == {
        "id": ("bigint", "NO"), "user_id": ("bigint", "YES"),
        "full_name": ("character varying", "NO"), "phone": ("character varying", "NO"),
        "email": ("character varying", "YES"), "created_at": ("timestamp with time zone", "NO"),
    }
    customer = Customer.objects.create(full_name="Ana Pérez", phone="70012345")
    assert customer.pk > 0
    assert customer.created_at.utcoffset().total_seconds() == 0
    assert customer.user_id is None
    assert customer.email is None


def test_customer_identity_is_optional_but_unique():
    user = User.objects.create(auth0_sub="customer-constraint|user", full_name="Usuario")
    Customer.objects.create(user=user, full_name="Ana", phone="70012345")
    with pytest.raises(IntegrityError), transaction.atomic():
        Customer.objects.create(user=user, full_name="Otra persona", phone="70012345")
    Customer.objects.create(full_name="Otra persona", phone="70012345")
    Customer.objects.create(full_name="Otra persona", phone="70012345")
    with pytest.raises(IntegrityError), transaction.atomic():
        Customer.objects.create(user_id=9223372036854775807, full_name="Sin identidad", phone="70012345")
        connection.check_constraints()


def test_customers_explicit_schema_and_search_indexes():
    with connection.cursor() as cursor:
        cursor.execute("SET LOCAL search_path TO public")
    customer = Customer.objects.create(full_name="Nombre repetido", phone="70012345", email="shared@example.test")
    assert str(Customer.objects.get(pk=customer.pk)) == "Nombre repetido"
    Customer.objects.create(full_name="Nombre repetido", phone="70012345", email="shared@example.test")
    with connection.cursor() as cursor:
        cursor.execute("SELECT indexname, indexdef FROM pg_indexes WHERE schemaname = 'content' AND tablename = 'customers'")
        indexes = dict(cursor.fetchall())
    assert "gin_trgm_ops" in indexes["customers_name_search"]
    assert "gin_trgm_ops" in indexes["customers_phone_search"]
    assert "full_name, id" in indexes["customers_name_order"]
    assert "created_at, id" in indexes["customers_date_order"]
