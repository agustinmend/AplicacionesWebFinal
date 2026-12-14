from app.repositories.health import check_database


def get_health():
    check_database()
    return {"status": "ok", "service": "flask", "database": "ok"}
