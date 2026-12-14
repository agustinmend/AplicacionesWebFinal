from sqlalchemy import text
from sqlalchemy.exc import OperationalError

from app.extensions import db


def check_database():
    result = db.session.execute(text("SELECT 1, current_schema()")).one()
    if result != (1, "content"):
        raise OperationalError("Esquema content no disponible", None, None)
