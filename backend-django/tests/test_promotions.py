from datetime import datetime, timedelta, timezone
from decimal import Decimal

import pytest
from django.db import IntegrityError, connection, transaction

from core.models import Promotion, User

pytestmark = pytest.mark.django_db


@pytest.fixture
def values():
    start = datetime(2026, 12, 15, tzinfo=timezone.utc)
    user = User.objects.create(auth0_sub="promotion-schema|user", full_name="Administrador")
    return {"name": "Navidad", "discount_type": "PERCENTAGE", "discount_value": Decimal("10"), "starts_at": start, "ends_at": start + timedelta(days=10), "created_by": user}


def test_exact_promotion_columns_and_schema(values):
    with connection.cursor() as cursor:
        cursor.execute("SELECT column_name FROM information_schema.columns WHERE table_schema='content' AND table_name='promotions'")
        assert {row[0] for row in cursor.fetchall()} == {"id", "name", "description", "discount_type", "discount_value", "starts_at", "ends_at", "is_active", "created_by_id"}
        cursor.execute("SET LOCAL search_path TO public")
    promotion = Promotion.objects.create(**values)
    assert Promotion.objects.get(pk=promotion.pk).is_active is True
    assert str(promotion) == "Navidad"
    assert promotion.created_by_id == values["created_by"].id


@pytest.mark.parametrize("field,value", [
    ("discount_type", "UNKNOWN"), ("discount_value", Decimal("0")), ("discount_value", Decimal("-1")),
    ("discount_value", Decimal("100.01")), ("is_active", None), ("created_by_id", 9223372036854775807),
])
def test_promotion_database_constraints(values, field, value):
    if field == "created_by_id":
        del values["created_by"]
    values[field] = value
    with pytest.raises(IntegrityError), transaction.atomic():
        Promotion.objects.create(**values)
        with connection.cursor() as cursor:
            cursor.execute("SET CONSTRAINTS ALL IMMEDIATE")


@pytest.mark.parametrize("days", [0, -1])
def test_end_must_be_after_start(values, days):
    values["ends_at"] = values["starts_at"] + timedelta(days=days)
    with pytest.raises(IntegrityError), transaction.atomic():
        Promotion.objects.create(**values)


def test_duplicate_names_overlapping_dates_and_fixed_above_100_are_allowed(values):
    for _ in range(2):
        Promotion.objects.create(**{**values, "discount_type": "FIXED", "discount_value": Decimal("150")})
    assert Promotion.objects.filter(name="Navidad").count() == 2


def test_promotion_query_indexes_exist():
    with connection.cursor() as cursor:
        cursor.execute("SELECT indexname FROM pg_indexes WHERE schemaname='content' AND tablename='promotions'")
        indexes = {row[0] for row in cursor.fetchall()}
    assert {"promotions_name_order", "promotions_start_order", "promotions_end_order", "promotions_validity", "promotions_name_search"} <= indexes


def test_promotion_description_is_nullable_text():
    field = Promotion._meta.get_field("description")
    assert field.null and field.get_internal_type() == "TextField"
