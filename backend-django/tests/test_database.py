import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

from core.repositories.health import check_database

pytestmark = pytest.mark.django_db


def test_postgresql_connection_and_schema():
    check_database()
    assert connection.vendor == "postgresql"


def test_initial_migrations_applied_in_content():
    executor = MigrationExecutor(connection)
    assert executor.migration_plan(executor.loader.graph.leaf_nodes()) == []
    with connection.cursor() as cursor:
        cursor.execute("SELECT tablename FROM pg_tables WHERE schemaname = 'content'")
        tables = {row[0] for row in cursor.fetchall()}
        cursor.execute("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
        assert cursor.fetchall() == []
    assert tables == {
        "django_migrations", "django_content_type", "django_admin_log", "django_session",
        "auth_user", "auth_group", "auth_permission", "auth_group_permissions",
        "auth_user_groups", "auth_user_user_permissions", "users", "customers",
        "products", "product_categories", "commercial_policies", "promotions", "branches", "inventory", "inventory_movements", "prescriptions", "orders", "order_items", "payments", "cash_expenses", "cash_closings",
    }


def test_only_approved_domain_models():
    from django.apps import apps

    assert {model._meta.db_table for model in apps.get_app_config("core").get_models()} == {
        'content"."users', 'content"."customers', 'content"."products',
        'content"."product_categories', 'content"."commercial_policies', 'content"."promotions',
        'content"."branches', 'content"."inventory', 'content"."inventory_movements',
        'content"."prescriptions', 'content"."orders', 'content"."order_items', 'content"."payments', 'content"."cash_expenses', 'content"."cash_closings',
    }


def test_user_model_uses_explicit_schema():
    from core.models import User

    with connection.cursor() as cursor:
        cursor.execute("SET LOCAL search_path TO public")
    user = User.objects.create(auth0_sub="schema-test|user", full_name="Usuario")
    assert User.objects.get(pk=user.pk).full_name == "Usuario"
    assert str(user) == "Usuario"
