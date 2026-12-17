
from flask import render_template, request
from app.shop import shop_bp
from app.models import Product, Category, User, TokenBlocklist
from utils.decorators import verify_access_token
from sqlalchemy import or_, func
from app.extensions import db
import math


# =========================================
# HOMEPAGE
# =========================================

@shop_bp.route("/", methods=["GET"])
def homepage():

    # =========================================
    # AUTHENTICATED CUSTOMER
    # =========================================

    user = None

    token = request.cookies.get("access_token")

    if token:

        payload = verify_access_token(token)

        if payload:

            revoked_token = TokenBlocklist.query.filter_by(
                jti=payload["jti"]
            ).first()

            if not revoked_token:

                user = User.query.filter_by(
                    id=int(payload["sub"])
                ).first()

    # =========================================
    # SEARCH AND FILTER PARAMETERS
    # =========================================

    search = request.args.get("q", "").strip()
    sort_by = request.args.get("sort", "default")

    selected_categories = request.args.getlist("category")
    selected_availability = request.args.getlist("availability")

    # =========================================
    # DYNAMIC PRICE RANGE
    # =========================================

    db_max_price = db.session.query(
        func.max(Product.price)
    ).scalar()

    slider_max = (
        math.ceil(float(db_max_price) / 50) * 50
        if db_max_price else 5000
    )

    max_price = request.args.get(
        "max_price",
        default=slider_max,
        type=int
    )

    # =========================================
    # BUILD PRODUCT QUERY
    # =========================================

    query = Product.query.join(Category)

    # Search products and categories

    if search:

        pattern = f"%{search}%"

        query = query.filter(
            or_(
                Product.name.ilike(pattern),
                Category.name.ilike(pattern),
            )
        )

    # Filter by category

    if selected_categories:

        query = query.filter(
            Category.name.in_(selected_categories)
        )

    # Filter by availability

    if len(selected_availability) == 1:

        if selected_availability[0] == "in-stock":

            query = query.filter(
                Product.stock > 0
            )

        elif selected_availability[0] == "out-of-stock":

            query = query.filter(
                Product.stock == 0
            )

    # Filter by maximum price

    if max_price is not None:

        query = query.filter(
            Product.price <= max_price
        )

    # =========================================
    # SORT PRODUCTS
    # =========================================

    if sort_by == "low":

        query = query.order_by(
            Product.price.asc()
        )

    elif sort_by == "high":

        query = query.order_by(
            Product.price.desc()
        )

    elif sort_by == "name":

        query = query.order_by(
            Product.name.asc()
        )

    else:

        query = query.order_by(
            Product.id.desc()
        )

    # =========================================
    # RETRIEVE PRODUCTS AND CATEGORIES
    # =========================================

    products = query.all()

    categories = Category.query.order_by(
        Category.name.asc()
    ).all()

    # =========================================
    # RENDER HOMEPAGE
    # =========================================

    return render_template(
        "index.html",
        user=user,
        products=products,
        categories=categories,
        search=search,
        sort_by=sort_by,
        selected_categories=selected_categories,
        selected_availability=selected_availability,
        max_price=max_price,
        slider_max=slider_max,
    )
