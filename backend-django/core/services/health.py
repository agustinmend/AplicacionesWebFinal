from core.repositories.health import check_database


def check_health():
    check_database()
