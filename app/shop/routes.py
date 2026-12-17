from flask import render_template, redirect, url_for, flash, request
from app.shop import shop_bp
from app.models import User, TokenBlocklist
from utils.decorators import token_required, verify_access_token
from app.models import Product, Category
from sqlalchemy import or_, func
from app.extensions import db
import math

from decimal import Decimal
from sqlalchemy.exc import SQLAlchemyError

from app.models import (
    Address,
    CartItem,
    Order,
    OrderItem,
    OrderStatus,
    PaymentStatus
)

@shop_bp.route("/customer-profile", methods=["GET"])
@token_required
def customer_profile(payload):

    user = User.query.filter_by(id=int(payload["sub"])).first()

    if not user:
        flash("Customer account not found.", "error")
        return redirect(url_for("account.login_page"))

    return render_template("customer/customer_profile.html", user=user)


@shop_bp.route("/", methods=["GET"])
def homepage():
    # 1. Read filter/search/sort parameters from request.args
    search = request.args.get("q", "").strip()
    sort_by = request.args.get("sort", "default")
    selected_categories = request.args.getlist("category")
    selected_availability = request.args.getlist("availability")

    # Dynamically get highest product price for the slider ceiling (defaults to 5000)
    db_max_price = db.session.query(func.max(Product.price)).scalar()
    slider_max = math.ceil(float(db_max_price) / 50) * 50 if db_max_price else 5000
    max_price = request.args.get("max_price", default=slider_max, type=int)

    # 2. Build query
    query = Product.query.join(Category)

    if search:
        pattern = f"%{search}%"
        query = query.filter(
            or_(
                Product.name.ilike(pattern),
                Category.name.ilike(pattern),
            )
        )

    if selected_categories:
        query = query.filter(Category.name.in_(selected_categories))

    # Only filter stock if exactly one checkbox is ticked
    if len(selected_availability) == 1:
        if selected_availability[0] == "in-stock":
            query = query.filter(Product.stock > 0)
        elif selected_availability[0] == "out-of-stock":
            query = query.filter(Product.stock == 0)

    if max_price is not None:
        query = query.filter(Product.price <= max_price)

    # 3. Apply sorting
    if sort_by == "low":
        query = query.order_by(Product.price.asc())
    elif sort_by == "high":
        query = query.order_by(Product.price.desc())
    elif sort_by == "name":
        query = query.order_by(Product.name.asc())
    else:
        query = query.order_by(Product.id.desc())

    products = query.all()
    categories = Category.query.order_by(Category.name.asc()).all()

    return render_template(
        "index.html",
        products=products,
        categories=categories,
        search=search,
        sort_by=sort_by,
        selected_categories=selected_categories,
        selected_availability=selected_availability,
        max_price=max_price,
        slider_max=slider_max,
    )


# Filters route
