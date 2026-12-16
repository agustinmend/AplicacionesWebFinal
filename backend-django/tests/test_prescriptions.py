from datetime import date
from decimal import Decimal

import pytest
from django.db import IntegrityError, connection, transaction

from core.models import Branch, Customer, Prescription, User

pytestmark = pytest.mark.django_db


@pytest.fixture
def values():
    customer = Customer.objects.create(full_name="Cliente de graduaciones", phone="70012345")
    user = User.objects.create(auth0_sub="prescriptions-schema|user", full_name="Optometrista")
    return {"customer": customer, "registered_by": user, "branch": Branch.objects.first(), "origin": "INTERNAL", "prescribed_at": date(2026, 12, 15), "right_sphere": Decimal("0")}


def test_exact_seventeen_columns_and_explicit_schema(values):
    expected = {"id", "customer_id", "registered_by_id", "branch_id", "origin", "external_professional", "prescribed_at",
                "right_sphere", "right_cylinder", "right_axis", "right_addition", "right_pupillary_distance",
                "left_sphere", "left_cylinder", "left_axis", "left_addition", "left_pupillary_distance"}
    with connection.cursor() as cursor:
        cursor.execute("SELECT column_name FROM information_schema.columns WHERE table_schema='content' AND table_name='prescriptions'")
        assert {row[0] for row in cursor.fetchall()} == expected
        cursor.execute("SET LOCAL search_path TO public")
    prescription = Prescription.objects.create(**values)
    prescription.refresh_from_db()
    assert prescription.right_sphere == Decimal("0.00")
    assert prescription.left_sphere is None
    assert prescription.external_professional is None
    assert str(prescription) == "INTERNAL - 2026-12-15"


@pytest.mark.parametrize("field,value", [
    ("origin", "UNKNOWN"), ("external_professional", "Profesional externo"),
    ("right_axis", -1), ("right_axis", 181), ("left_axis", -1), ("left_axis", 181),
    ("right_pupillary_distance", Decimal("0")), ("left_pupillary_distance", Decimal("-1")),
    ("right_sphere", None), ("customer_id", 9223372036854775807),
])
def test_database_constraints(values, field, value):
    if field == "customer_id":
        del values["customer"]
    values[field] = value
    with pytest.raises(IntegrityError), transaction.atomic():
        Prescription.objects.create(**values)
        with connection.cursor() as cursor:
            cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")


def test_origins_signed_measurements_zero_and_immutable_history(values):
    first = Prescription.objects.create(**{**values, "right_sphere": Decimal("-1.50"), "right_cylinder": Decimal("-0.75"), "right_axis": 0, "left_axis": 180})
    second = Prescription.objects.create(**{**values, "origin": "EXTERNAL", "external_professional": "Profesional identificado", "left_sphere": Decimal("2.25")})
    first.refresh_from_db()
    assert first.right_sphere == Decimal("-1.50")
    assert second.left_sphere == Decimal("2.25")
    assert Prescription.objects.filter(customer=values["customer"]).count() == 2


def test_indexes_for_customer_dates_and_filters():
    with connection.cursor() as cursor:
        cursor.execute("SELECT indexname FROM pg_indexes WHERE schemaname='content' AND tablename='prescriptions'")
        indexes = {row[0] for row in cursor.fetchall()}
    assert {"prescriptions_customer_date", "prescriptions_date_order", "prescriptions_branch_date", "prescriptions_origin_date"} <= indexes
