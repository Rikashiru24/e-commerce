import pytest
from app import create_app
from app.extensions import db
from app.models import User, Gender
from utils.decorators import create_access_token


@pytest.fixture
def app():
    app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "SQLALCHEMY_ENGINE_OPTIONS": {},
            "WTF_CSRF_ENABLED": False,
            "SECRET_KEY": "test-secret-key",
        }
    )

    with app.app_context():
        db.create_all()
        yield app
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def bypass_admin_auth(app, client):
    with app.app_context():
        admin = User(
            id=1,
            first_name="Admin",
            last_name="User",
            gender=Gender.MALE,
            email="admin@test.com",
            password_hash="hashed-password",
            is_admin=True,
        )
        db.session.add(admin)
        db.session.commit()

        token = create_access_token(admin.id)

    client.set_cookie("access_token", token)