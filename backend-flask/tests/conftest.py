import pytest

from app import create_app

pytest_plugins = ["test_support.auth"]


@pytest.fixture
def app():
    return create_app({"TESTING": True})


@pytest.fixture
def client(app):
    return app.test_client()
