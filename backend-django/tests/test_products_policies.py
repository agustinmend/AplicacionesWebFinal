from decimal import Decimal
from importlib import import_module

import pytest
from django.apps import apps
from django.db import IntegrityError, connection, transaction

from core.models import CommercialPolicy, Product, ProductCategory, User

pytestmark = pytest.mark.django_db


def test_exact_product_tables_and_columns():
    expected = {
        "product_categories": {"id", "name", "description"},
        "products": {"id", "category_id", "name", "description", "brand", "material", "color", "size", "cost", "sale_price", "image_url", "tracks_stock", "requires_prescription", "requires_manufacturing", "is_active", "updated_at"},
        "commercial_policies": {"id", "default_markup_percentage", "receptionist_sale_limit", "receptionist_max_discount", "minimum_deposit_percentage", "updated_by_id", "updated_at"},
    }
    with connection.cursor() as cursor:
        for table, columns in expected.items():
            cursor.execute("SELECT column_name FROM information_schema.columns WHERE table_schema='content' AND table_name=%s", [table])
            assert {row[0] for row in cursor.fetchall()} == columns


def test_initial_catalogs_and_policy_are_idempotent():
    assert set(ProductCategory.objects.values_list("name", flat=True)) == {"Monturas", "Lentes", "Accesorios", "Materiales", "Tratamientos", "Servicios"}
    policy = CommercialPolicy.objects.get(pk=1)
    assert policy.default_markup_percentage == Decimal("30.00")
    assert policy.receptionist_sale_limit == Decimal("1000.00")
    assert policy.receptionist_max_discount == Decimal("20.00")
    assert policy.minimum_deposit_percentage == Decimal("50.00")
    assert policy.updated_by_id is None
    policy.default_markup_percentage = Decimal("45.00")
    policy.save()
    migration = import_module("core.migrations.0005_initial_categories_and_policies")
    with connection.schema_editor() as editor:
        migration.initialize_catalogs(apps, editor)
    assert CommercialPolicy.objects.count() == 1
    assert ProductCategory.objects.count() == 6
    assert CommercialPolicy.objects.get(pk=1).default_markup_percentage == Decimal("45.00")
    assert Product.objects.count() == 0


@pytest.mark.parametrize("field,value", [
    ("id", 2), ("default_markup_percentage", Decimal("-1")),
    ("receptionist_sale_limit", Decimal("0")), ("receptionist_max_discount", Decimal("-1")),
    ("minimum_deposit_percentage", Decimal("0")), ("minimum_deposit_percentage", Decimal("101")),
])
def test_policy_database_constraints(field, value):
    with pytest.raises(IntegrityError), transaction.atomic():
        CommercialPolicy.objects.filter(pk=1).update(**{field: value})


@pytest.mark.parametrize("field", ["cost", "sale_price"])
def test_nonnegative_money_enforced_in_database(field):
    values = {"category": ProductCategory.objects.first(), "name": "Montura", "tracks_stock": True, "cost": Decimal("100"), "sale_price": Decimal("150")}
    values[field] = Decimal("-1")
    with pytest.raises(IntegrityError), transaction.atomic():
        Product.objects.create(**values)


def test_products_defaults_and_explicit_content_schema():
    category = ProductCategory.objects.first()
    with connection.cursor() as cursor:
        cursor.execute("SET LOCAL search_path TO public")
    product = Product.objects.create(category=category, name="Montura", tracks_stock=True, cost=Decimal("100"), sale_price=Decimal("90"))
    assert product.is_active
    assert not product.requires_manufacturing
    assert not product.requires_prescription
    assert product.updated_at is not None
    assert Product.objects.get(pk=product.pk).sale_price == Decimal("90.00")
    assert str(product) == "Montura"


def test_category_names_unique_and_product_names_not_unique():
    category = ProductCategory.objects.first()
    with pytest.raises(IntegrityError), transaction.atomic():
        ProductCategory.objects.create(name=category.name)
    for _ in range(2):
        Product.objects.create(category=category, name="Mismo nombre", tracks_stock=False, cost=Decimal("0"), sale_price=Decimal("0"))
    assert Product.objects.filter(name="Mismo nombre").count() == 2


def test_policy_foreign_key_and_audit_fields():
    user = User.objects.create(auth0_sub="policy-schema|user", full_name="Administrador")
    policy = CommercialPolicy.objects.get(pk=1)
    policy.updated_by = user
    policy.save()
    assert policy.updated_by_id == user.pk
    assert policy.updated_at is not None
