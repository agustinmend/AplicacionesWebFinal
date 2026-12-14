from django.db import connection


def ensure_content_schema():
    with connection.cursor() as cursor:
        cursor.execute("CREATE SCHEMA IF NOT EXISTS content")
