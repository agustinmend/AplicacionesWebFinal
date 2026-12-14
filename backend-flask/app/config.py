import os

from sqlalchemy import URL


class Config:
    SECRET_KEY = os.environ["FLASK_SECRET_KEY"]
    DEBUG = os.getenv("FLASK_DEBUG", "false").lower() == "true"
    SQLALCHEMY_DATABASE_URI = URL.create(
        "postgresql+psycopg",
        username=os.environ["POSTGRES_USER"],
        password=os.environ["POSTGRES_PASSWORD"],
        host=os.environ["POSTGRES_HOST"],
        port=int(os.getenv("POSTGRES_PORT", "5432")),
        database=os.environ["POSTGRES_DB"],
    )
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "connect_args": {"options": "-csearch_path=content", "connect_timeout": 5},
    }
    CORS_ORIGINS = os.environ["CORS_ALLOWED_ORIGINS"].split(",")
