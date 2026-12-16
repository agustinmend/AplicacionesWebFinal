from django.db.backends.signals import connection_created

pytest_plugins = ["test_support.auth"]


def prepare_schema(sender, connection, **kwargs):
    with connection.cursor() as cursor:
        cursor.execute("CREATE SCHEMA IF NOT EXISTS content")


connection_created.connect(prepare_schema, dispatch_uid="integration_content_schema")
