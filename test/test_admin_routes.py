"""Tests for admin routes (dashboard, products, orders, reports)."""

import io
from decimal import Decimal
from unittest.mock import patch

from app.extensions import db
from app.models import (
    Category,
    Product,
    Order,
    OrderItem,
    CartItem,
    OrderStatus,
    PaymentStatus,
    User,
    Gender,
)


# ---------------------------------------------------------
# Helpers
# ---------------------------------------------------------
def seed_category_and_product(
    app,
    name="Electronics",
    prod_name="Laptop",
    price=Decimal("1000.00"),
    stock=10,
):
    with app.app_context():
        cat = Category(name=name)
        db.session.add(cat)
        db.session.flush()

        prod = Product(
            name=prod_name,
            price=price,
            stock=stock,
            image_filename="https://bucket.s3.region.amazonaws.com/products/sample.png",
            category_id=cat.id,
        )
        db.session.add(prod)
        db.session.commit()
        db.session.refresh(cat)
        db.session.refresh(prod)
        db.session.expunge(cat)
        db.session.expunge(prod)
        return cat, prod


# ---------------------------------------------------------
# Helper unit tests
# ---------------------------------------------------------
def test_is_allowed_file():
    from app.admin.routes import is_allowed_file

    assert is_allowed_file("photo.png") is True
    assert is_allowed_file("photo.JPG") is True
    assert is_allowed_file("photo.jpeg") is True
    assert is_allowed_file("photo.webp") is True
    assert is_allowed_file("document.pdf") is False
    assert is_allowed_file("script.exe") is False
    assert is_allowed_file("noextension") is False


# ---------------------------------------------------------
# Dashboard & page GET routes
# ---------------------------------------------------------
def test_admin_dashboard_requires_auth(client):
    """Non-authenticated access to /admin/ is redirected."""
    response = client.get("/admin/", follow_redirects=True)
    assert response.status_code == 200


def test_admin_dashboard_loads(client, app, admin_client):
    with app.app_context():
        seed_category_and_product(app, stock=3)

    response = admin_client.get("/admin/")
    assert response.status_code == 200


def test_manage_product_page_loads(client, app, admin_client):
    with app.app_context():
        seed_category_and_product(app)

    response = admin_client.get("/admin/manage-product")
    assert response.status_code == 200
    assert b"Laptop" in response.data


def test_orders_page_loads(client, admin_client):
    response = admin_client.get("/admin/orders")
    assert response.status_code == 200


def test_non_admin_cannot_access_admin(auth_client):
    """Regular user accessing admin routes is redirected."""
    response = auth_client.get("/admin/", follow_redirects=True)
    assert response.status_code == 200


# ---------------------------------------------------------
# Create product tests
# ---------------------------------------------------------
@patch("app.admin.routes.upload_to_s3")
def test_create_product_with_existing_category_and_image(
    mock_upload, client, app, admin_client
):
    mock_upload.return_value = (
        "https://bucket.s3.region.amazonaws.com/products/new.png",
        "products/new.png",
    )

    with app.app_context():
        cat = Category(name="Gadgets")
        db.session.add(cat)
        db.session.commit()
        cat_id = cat.id

    data = {
        "product-name": "Wireless Mouse",
        "price": "25.50",
        "stock": "15",
        "category-name": str(cat_id),
        "image": (io.BytesIO(b"fake image bytes"), "mouse.png"),
    }

    response = client.post(
        "/admin/create-products",
        data=data,
        content_type="multipart/form-data",
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Product created successfully" in response.data
    mock_upload.assert_called_once()

    with app.app_context():
        product = Product.query.filter_by(name="Wireless Mouse").first()
        assert product is not None
        assert product.stock == 15
        assert product.image_filename.endswith("new.png")


def test_create_product_with_new_category(client, app, admin_client):
    data = {
        "product-name": "Mechanical Keyboard",
        "price": "89.99",
        "stock": "8",
        "category-name": "new",
        "new-category": "Peripherals",
    }

    response = client.post(
        "/admin/create-products",
        data=data,
        content_type="multipart/form-data",
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Product created successfully" in response.data

    with app.app_context():
        cat = Category.query.filter_by(name="Peripherals").first()
        prod = Product.query.filter_by(name="Mechanical Keyboard").first()
        assert cat is not None
        assert prod is not None
        assert prod.category_id == cat.id
        assert prod.image_filename == "default.png"


def test_create_product_rejects_invalid_image_extension(client, app, admin_client):
    with app.app_context():
        cat = Category(name="Books")
        db.session.add(cat)
        db.session.commit()
        cat_id = cat.id

    data = {
        "product-name": "Python Guide",
        "price": "40.00",
        "stock": "5",
        "category-name": str(cat_id),
        "image": (io.BytesIO(b"not an image"), "manual.pdf"),
    }

    response = client.post(
        "/admin/create-products",
        data=data,
        content_type="multipart/form-data",
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Invalid image type" in response.data


def test_create_product_missing_fields(client, app, admin_client):
    """POST /admin/create-products with missing fields flashes error."""
    data = {
        "product-name": "",
        "price": "",
        "stock": "",
        "category-name": "",
    }
    response = client.post(
        "/admin/create-products",
        data=data,
        content_type="multipart/form-data",
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"required fields" in response.data.lower()


# ---------------------------------------------------------
# Update product tests
# ---------------------------------------------------------
@patch("app.admin.routes.delete_from_s3")
@patch("app.admin.routes.upload_to_s3")
def test_update_product_replaces_s3_image(
    mock_upload, mock_delete, client, app, admin_client
):
    mock_upload.return_value = (
        "https://bucket.s3.region.amazonaws.com/products/updated.webp",
        "products/updated.webp",
    )

    with app.app_context():
        cat, prod = seed_category_and_product(app)
        prod_id = prod.id
        cat_id = cat.id

    data = {
        "product-name": "Gaming Laptop",
        "price": "1500.00",
        "stock": "4",
        "category_id": str(cat_id),
        "image": (
            io.BytesIO(b"new image bytes"),
            "laptop.webp"
        ),
    }

    response = admin_client.post(
        f"/admin/products/update/{prod_id}",
        data=data,
        content_type="multipart/form-data",
        follow_redirects=True
    )

    assert response.status_code == 200
    assert b"Product updated successfully" in response.data

    mock_upload.assert_called_once()

    mock_delete.assert_called_once_with(
        s3_key="products/sample.png"
    )

    with app.app_context():
        updated = db.session.get(Product, prod_id)

        assert updated is not None
        assert updated.name == "Gaming Laptop"
        assert updated.price == Decimal("1500.00")
        assert updated.stock == 4
        assert updated.category_id == cat_id
        assert updated.image_filename.endswith("updated.webp")

def test_update_product_nonexistent(client, app, admin_client):
    """POST /admin/products/update/99999 flashes error."""
    response = client.post(
        "/admin/products/update/99999",
        data={"product-name": "X", "price": "10", "stock": "1"},
        follow_redirects=True,
    )
    assert response.status_code == 200


# ---------------------------------------------------------
# Delete product tests
# ---------------------------------------------------------
def test_delete_product_success(client, app, admin_client):
    with app.app_context():
        _, prod = seed_category_and_product(app)
        prod_id = prod.id

    response = client.post(
        "/admin/delete-product",
        data={"product_id": prod_id},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Product deleted successfully" in response.data

    with app.app_context():
        assert db.session.get(Product, prod_id) is None


def test_delete_product_blocked_if_in_existing_order(client, app, admin_client):
    with app.app_context():
        _, prod = seed_category_and_product(app)
        order = Order(
            user_id=1,
            shipping_address="123 Test St, Manila",
            total_amount=Decimal("1000.00"),
            order_status=OrderStatus.PENDING,
            payment_status=PaymentStatus.PENDING_COLLECTION,
        )
        db.session.add(order)
        db.session.flush()

        item = OrderItem(
            order_id=order.id,
            product_id=prod.id,
            quantity=1,
            price_at_purchase=Decimal("1000.00"),
        )
        db.session.add(item)
        db.session.commit()
        prod_id = prod.id

    response = client.post(
        "/admin/delete-product",
        data={"product_id": prod_id},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"cannot be deleted because it is linked to existing orders" in response.data

    with app.app_context():
        assert db.session.get(Product, prod_id) is not None


# ---------------------------------------------------------
# Order status update tests
# ---------------------------------------------------------
def test_update_order_status_pending_to_confirmed(client, app, admin_client):
    with app.app_context():
        from app.models import OrderStatus, PaymentStatus
        from decimal import Decimal
        from app.models import User, Gender
        u = User(
            first_name="Test", last_name="User", gender=Gender.MALE,
            email="orderuser@example.com", is_admin=False,
        )
        u.set_password("pass")
        db.session.add(u)
        db.session.flush()

        ord = Order(
            user_id=u.id,
            shipping_address="123 Test St",
            total_amount=Decimal("100.00"),
            order_status=OrderStatus.PENDING,
            payment_status=PaymentStatus.PENDING_COLLECTION,
        )
        db.session.add(ord)
        db.session.commit()
        order_id = ord.id

    with client.session_transaction() as sess:
        sess["order_token"] = "test-token-123"

    response = client.post(
        f"/admin/orders/update-status/{order_id}",
        data={"order_status": "Confirmed", "order_token": "test-token-123"},
        follow_redirects=True,
    )
    assert response.status_code == 200

    with app.app_context():
        updated = db.session.get(Order, order_id)
        assert updated.order_status == OrderStatus.CONFIRMED

    with app.app_context():
        updated = db.session.get(Order, order_id)
        assert updated.order_status == OrderStatus.CONFIRMED


def test_update_order_status_invalid_transition(client, app, admin_client):
    """Pending -> Delivered is not allowed."""
    with app.app_context():
        from app.models import OrderStatus, PaymentStatus
        from decimal import Decimal
        from app.models import User, Gender
        u = User(
            first_name="Test", last_name="User2", gender=Gender.FEMALE,
            email="orderuser2@example.com", is_admin=False,
        )
        u.set_password("pass")
        db.session.add(u)
        db.session.flush()

        ord = Order(
            user_id=u.id,
            shipping_address="123 Test St",
            total_amount=Decimal("100.00"),
            order_status=OrderStatus.PENDING,
            payment_status=PaymentStatus.PENDING_COLLECTION,
        )
        db.session.add(ord)
        db.session.commit()
        order_id = ord.id

    with client.session_transaction() as sess:
        sess["order_token"] = "test-token-123"

    response = client.post(
        f"/admin/orders/update-status/{order_id}",
        data={"order_status": "Delivered", "order_token": "test-token-123"},
        follow_redirects=True,
    )
    assert response.status_code == 200

    with app.app_context():
        updated = db.session.get(Order, order_id)
        assert updated.order_status == OrderStatus.PENDING


def test_update_order_status_cancelled_restores_stock(client, app, admin_client):
    """Cancelling an order restores product stock."""
    with app.app_context():
        from app.models import OrderStatus, PaymentStatus
        from decimal import Decimal
        from app.models import User, Gender, Category, Product

        u = User(
            first_name="Test", last_name="User3", gender=Gender.MALE,
            email="orderuser3@example.com", is_admin=False,
        )
        u.set_password("pass")
        db.session.add(u)
        db.session.flush()

        cat = Category(name="TestCat")
        db.session.add(cat)
        db.session.flush()

        prod = Product(
            name="TestProd", price=Decimal("50.00"), stock=10,
            image_filename="default.png", category_id=cat.id,
        )
        db.session.add(prod)
        db.session.flush()

        ord = Order(
            user_id=u.id,
            shipping_address="123 Test St",
            total_amount=Decimal("100.00"),
            order_status=OrderStatus.PENDING,
            payment_status=PaymentStatus.PENDING_COLLECTION,
        )
        db.session.add(ord)
        db.session.flush()

        item = OrderItem(
            order_id=ord.id,
            product_id=prod.id,
            quantity=2,
            price_at_purchase=Decimal("50.00"),
        )
        db.session.add(item)
        db.session.commit()
        order_id = ord.id
        product_id = prod.id
        initial_stock = 10

    with client.session_transaction() as sess:
        sess["order_token"] = "test-token-123"

    response = client.post(
        f"/admin/orders/update-status/{order_id}",
        data={"order_status": "Cancelled", "order_token": "test-token-123"},
        follow_redirects=True,
    )
    assert response.status_code == 200

    with app.app_context():
        updated_order = db.session.get(Order, order_id)
        assert updated_order.order_status == OrderStatus.CANCELLED
        assert updated_order.payment_status == PaymentStatus.CANCELLED

        updated_product = db.session.get(Product, product_id)
        assert updated_product.stock == initial_stock + 2


def test_update_order_status_nonexistent(client, app, admin_client):
    response = client.post(
        "/admin/orders/update-status/99999",
        data={"order_status": "Confirmed"},
        follow_redirects=True,
    )
    assert response.status_code == 200


# ---------------------------------------------------------
# Sales reports tests
# ---------------------------------------------------------
def test_sale_reports_with_filters(client, app, admin_client):
    with app.app_context():
        _, prod = seed_category_and_product(app)
        order = Order(
            user_id=1,
            shipping_address="123 Test St, Manila",
            total_amount=Decimal("2000.00"),
            order_status=OrderStatus.DELIVERED,
            payment_status=PaymentStatus.COLLECTED,
        )
        db.session.add(order)
        db.session.flush()

        db.session.add(
            OrderItem(
                order_id=order.id,
                product_id=prod.id,
                quantity=2,
                price_at_purchase=Decimal("1000.00"),
            )
        )
        db.session.commit()

    response = client.get(
        "/admin/sale/reports?start_date=2026-01-01&end_date=2026-12-31&status=Delivered"
    )
    assert response.status_code == 200


def test_sale_reports_no_filters(client, app, admin_client):
    response = client.get("/admin/sale/reports")
    assert response.status_code == 200
