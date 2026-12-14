from django.db import OperationalError, connection


def check_database():
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1, current_schema()")
        if cursor.fetchone() != (1, "content"):
            raise OperationalError("Esquema content no disponible")
