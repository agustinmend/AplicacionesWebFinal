from sqlalchemy import inspect, text

from app.extensions import db
from app.repositories.health import check_database


def test_postgresql_connection_and_schema(app):
    with app.app_context():
        check_database()
        assert db.engine.dialect.name == "postgresql"
        assert db.session.execute(text("SELECT current_schema()")).scalar_one() == "content"


def test_flask_only_maps_approved_tables_without_creating_them(app):
    with app.app_context():
        assert set(db.metadata.tables) == {"content.users", "content.customers", "content.products", "content.product_categories", "content.commercial_policies", "content.promotions", "content.branches", "content.inventory", "content.inventory_movements", "content.prescriptions", "content.orders", "content.order_items", "content.payments"}
        assert "django_migrations" in inspect(db.engine).get_table_names(schema="content")
        assert {column["name"] for column in inspect(db.engine).get_columns("users", schema="content")} == {
            "id", "auth0_sub", "full_name", "email",
        }
