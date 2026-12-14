from core.repositories.health import check_database


def get_health():
    check_database()
    return {"status": "ok", "service": "django", "database": "ok"}
