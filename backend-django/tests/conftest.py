from django.db.backends.signals import connection_created

pytest_plugins = ["test_support.auth"]


def prepare_test_schema(sender, connection, **kwargs):
    # pytest-django crea una BD aislada: preparar content antes de sus migraciones.
    with connection.cursor() as cursor:
        cursor.execute("CREATE SCHEMA IF NOT EXISTS content")


connection_created.connect(prepare_test_schema, dispatch_uid="test_content_schema")
