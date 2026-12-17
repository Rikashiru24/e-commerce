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
)


# ---------------------------------------------------------
# Helper Functions
# ---------------------------------------------------------
def seed_category_and_product(
    name="Electronics",
    prod_name="Laptop",
    price=Decimal("1000.00"),
    stock=10,
):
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
    return cat, prod


# ---------------------------------------------------------
# 1. Helper Unit Tests
# ---------------------------------------------------------
def test_is_allowed_file():
    # Update 'app.admin.routes' to match the actual module path of your file
    from app.admin.routes import is_allowed_file

    assert is_allowed_file("photo.png") is True
    assert is_allowed_file("photo.JPG") is True
    assert is_allowed_file("photo.jpeg") is True
    assert is_allowed_file("photo.webp") is True
    assert is_allowed_file("document.pdf") is False
    assert is_allowed_file("script.exe") is False
    assert is_allowed_file("noextension") is False


# ---------------------------------------------------------
# 2. Dashboard & Page GET Routes
# ---------------------------------------------------------
def test_admin_dashboard_loads(client, app, bypass_admin_auth):
    with app.app_context():
        seed_category_and_product(stock=3)  # Low stock item

    response = client.get("/admin/")
    assert response.status_code == 200


def test_manage_product_page_loads(client, app, bypass_admin_auth):
    with app.app_context():
        seed_category_and_product()

    response = client.get("/admin/manage-product")
    assert response.status_code == 200
    assert b"Laptop" in response.data


def test_orders_page_loads(client, bypass_admin_auth):
    response = client.get("/admin/orders")
    assert response.status_code == 200


# ---------------------------------------------------------
# 3. Create Product Tests
# ---------------------------------------------------------
@patch("app.admin.routes.upload_to_s3")
def test_create_product_with_existing_category_and_image(mock_upload, client, app, bypass_admin_auth):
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
    assert b"Product created successfully!" in response.data
    mock_upload.assert_called_once()

    with app.app_context():
        product = Product.query.filter_by(name="Wireless Mouse").first()
        assert product is not None
        assert product.stock == 15
        assert product.image_filename.endswith("new.png")


def test_create_product_with_new_category(client, app, bypass_admin_auth):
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
    assert b"Product created successfully!" in response.data

    with app.app_context():
        cat = Category.query.filter_by(name="Peripherals").first()
        prod = Product.query.filter_by(name="Mechanical Keyboard").first()
        assert cat is not None
        assert prod is not None
        assert prod.category_id == cat.id
        assert prod.image_filename == "default.png"


def test_create_product_rejects_invalid_image_extension(client, app, bypass_admin_auth):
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


# ---------------------------------------------------------
# 4. Update Product Tests
# ---------------------------------------------------------
@patch("app.admin.routes.delete_from_s3")
@patch("app.admin.routes.upload_to_s3")
def test_update_product_replaces_s3_image(mock_upload, mock_delete, client, app, bypass_admin_auth):
    mock_upload.return_value = (
        "https://bucket.s3.region.amazonaws.com/products/updated.webp",
        "products/updated.webp",
    )
    with app.app_context():
        _, prod = seed_category_and_product()
        prod_id = prod.id

    data = {
        "product-name": "Gaming Laptop",
        "price": "1500.00",
        "stock": "4",
        "image": (io.BytesIO(b"new image bytes"), "laptop.webp"),
    }

    response = client.post(
        f"/admin/products/update/{prod_id}",
        data=data,
        content_type="multipart/form-data",
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Product updated successfully" in response.data
    mock_upload.assert_called_once()
    mock_delete.assert_called_once_with(s3_key="products/sample.png")

    with app.app_context():
        updated = db.session.get(Product, prod_id)
        assert updated.name == "Gaming Laptop"
        assert updated.stock == 4


# ---------------------------------------------------------
# 5. Delete Product Tests
# ---------------------------------------------------------
def test_delete_product_success(client, app, bypass_admin_auth):
    with app.app_context():
        _, prod = seed_category_and_product()
        prod_id = prod.id

    response = client.post(
        "/admin/delete-product",
        data={"product_id": prod_id},
        follow_redirects=True,
    )

    assert response.status_code == 200
    assert b"Product deleted successfully!" in response.data

    with app.app_context():
        assert db.session.get(Product, prod_id) is None


def test_delete_product_blocked_if_in_existing_order(client, app, bypass_admin_auth):
    with app.app_context():
        _, prod = seed_category_and_product()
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
# 6. Sales Reports Tests
# ---------------------------------------------------------
def test_sale_reports_with_filters(client, app, bypass_admin_auth):
    with app.app_context():
        _, prod = seed_category_and_product()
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

    response = client.get("/admin/sale/reports?start_date=2026-01-01&end_date=2026-12-31&status=Delivered")
    assert response.status_code == 200
