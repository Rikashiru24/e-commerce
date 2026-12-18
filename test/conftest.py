import pytest
from app import create_app
from app.extensions import db
from app.models import User, Gender, Category, Product, Order, OrderItem
from utils.decorators import create_access_token
from decimal import Decimal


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
def user(app):
    """Create a regular (non-admin) user."""
    with app.app_context():
        u = User(
            first_name="John",
            last_name="Doe",
            gender=Gender.MALE,
            email="john@example.com",
            is_admin=False,
        )
        u.set_password("password123")
        db.session.add(u)
        db.session.commit()
        db.session.refresh(u)
        db.session.expunge(u)
        return u


@pytest.fixture
def admin_user(app):
    """Create an admin user."""
    with app.app_context():
        u = User(
            first_name="Admin",
            last_name="User",
            gender=Gender.MALE,
            email="admin@example.com",
            is_admin=True,
        )
        u.set_password("adminpassword")
        db.session.add(u)
        db.session.commit()
        db.session.refresh(u)
        db.session.expunge(u)
        return u


@pytest.fixture
def auth_client(client, user):
    """Test client authenticated as a regular user."""
    token = create_access_token(user.id)
    client.set_cookie("access_token", token)
    return client


@pytest.fixture
def admin_client(client, admin_user):
    """Test client authenticated as an admin."""
    token = create_access_token(admin_user.id)
    client.set_cookie("access_token", token)
    return client


@pytest.fixture
def bypass_admin_auth(app, admin_client):
    """Legacy fixture: admin authenticated client (kept for backward compat)."""
    return admin_client


@pytest.fixture
def category(app):
    """Create a product category."""
    with app.app_context():
        cat = Category(name="Electronics")
        db.session.add(cat)
        db.session.commit()
        db.session.refresh(cat)
        db.session.expunge(cat)
        return cat


@pytest.fixture
def product(app, category):
    """Create a sample product."""
    with app.app_context():
        prod = Product(
            name="Laptop",
            price=Decimal("1000.00"),
            stock=10,
            image_filename="default.png",
            category_id=category.id,
        )
        db.session.add(prod)
        db.session.commit()
        db.session.refresh(prod)
        db.session.expunge(prod)
        return prod


@pytest.fixture
def order(app, user, product):
    """Create a sample order with an order item."""
    from app.models import OrderStatus
    with app.app_context():
        ord = Order(
            user_id=user.id,
            shipping_address="123 Test St, Manila",
            total_amount=Decimal("2000.00"),
            order_status=OrderStatus.PENDING,
        )
        db.session.add(ord)
        db.session.flush()

        item = OrderItem(
            order_id=ord.id,
            product_id=product.id,
            quantity=2,
            price_at_purchase=Decimal("1000.00"),
        )
        db.session.add(item)
        db.session.commit()
        db.session.refresh(ord)
        db.session.expunge(ord)
        return ord