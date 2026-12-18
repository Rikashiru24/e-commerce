"""Tests for shop routes (homepage, search, filters, sorting)."""

from decimal import Decimal
from app.extensions import db
from app.models import Product, Category


# ---------------------------------------------------------
# HOMEPAGE
# ---------------------------------------------------------
def test_homepage_loads(client, product):
    """GET / should render the homepage with products."""
    response = client.get("/")
    assert response.status_code == 200
    assert b"Laptop" in response.data


def test_homepage_no_products(client):
    """GET / with no products shows empty state."""
    response = client.get("/")
    assert response.status_code == 200
    assert b"No products found" in response.data


# ---------------------------------------------------------
# SEARCH
# ---------------------------------------------------------
def test_homepage_search(client, product):
    """GET /?q=Laptop filters products by name."""
    response = client.get("/?q=Laptop")
    assert response.status_code == 200
    assert b"Laptop" in response.data


def test_homepage_search_no_results(client, product):
    """GET /?q=Nonexistent shows empty state."""
    response = client.get("/?q=NonexistentProduct123")
    assert response.status_code == 200
    assert b"No products found" in response.data


# ---------------------------------------------------------
# CATEGORY FILTER
# ---------------------------------------------------------
def test_homepage_category_filter(client, product, category):
    """GET /?category=Electronics filters by category."""
    response = client.get(f"/?category={category.name}")
    assert response.status_code == 200
    assert b"Laptop" in response.data


def test_homepage_category_filter_no_match(client, product, category):
    """GET /?category=EmptyCategory shows empty state."""
    response = client.get("/?category=EmptyCategory")
    assert response.status_code == 200
    assert b"No products found" in response.data


# ---------------------------------------------------------
# AVAILABILITY FILTER
# ---------------------------------------------------------
def test_homepage_in_stock_filter(client, product):
    """GET /?availability=in-stock shows in-stock products."""
    response = client.get("/?availability=in-stock")
    assert response.status_code == 200
    assert b"Laptop" in response.data


def test_homepage_out_of_stock_filter(client, app, product):
    """GET /?availability=out-of-stock shows out-of-stock products."""
    with app.app_context():
        prod = db.session.get(Product, product.id)
        prod.stock = 0
        db.session.commit()

    response = client.get("/?availability=out-of-stock")
    assert response.status_code == 200
    assert b"Laptop" in response.data


# ---------------------------------------------------------
# PRICE FILTER
# ---------------------------------------------------------
def test_homepage_price_filter(client, product):
    """GET /?max_price=500 filters products below price."""
    response = client.get("/?max_price=500")
    assert response.status_code == 200
    # Laptop costs 1000, so should not appear
    assert b"Laptop" not in response.data


# ---------------------------------------------------------
# SORTING
# ---------------------------------------------------------
def test_homepage_sort_low_to_high(client, app, product, category):
    """GET /?sort=low orders products by price ascending."""
    with app.app_context():
        cheap = Product(
            name="Cheap Item",
            price=Decimal("10.00"),
            stock=5,
            image_filename="default.png",
            category_id=category.id,
        )
        db.session.add(cheap)
        db.session.commit()

    response = client.get("/?sort=low")
    assert response.status_code == 200
    html = response.data.decode("utf-8")
    cheap_idx = html.find("Cheap Item")
    laptop_idx = html.find("Laptop")
    assert cheap_idx != -1
    assert laptop_idx != -1
    assert cheap_idx < laptop_idx


def test_homepage_sort_high_to_low(client, app, product, category):
    """GET /?sort=high orders products by price descending."""
    with app.app_context():
        cheap = Product(
            name="Cheap Item",
            price=Decimal("10.00"),
            stock=5,
            image_filename="default.png",
            category_id=category.id,
        )
        db.session.add(cheap)
        db.session.commit()

    response = client.get("/?sort=high")
    assert response.status_code == 200
    html = response.data.decode("utf-8")
    cheap_idx = html.find("Cheap Item")
    laptop_idx = html.find("Laptop")
    assert cheap_idx != -1
    assert laptop_idx != -1
    assert laptop_idx < cheap_idx


def test_homepage_sort_by_name(client, app, product, category):
    """GET /?sort=name orders products alphabetically."""
    response = client.get("/?sort=name")
    assert response.status_code == 200