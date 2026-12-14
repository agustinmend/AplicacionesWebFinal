from sqlalchemy import inspect, text

from app.extensions import db
from app.repositories.health import check_database


def test_postgresql_connection_and_schema(app):
    with app.app_context():
        check_database()
        assert db.engine.dialect.name == "postgresql"
        assert db.session.execute(text("SELECT current_schema()")).scalar_one() == "content"


def test_flask_has_no_domain_models(app):
    with app.app_context():
        assert not db.metadata.tables
        assert "django_migrations" in inspect(db.engine).get_table_names(schema="content")
