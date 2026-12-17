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
    Gender,
    Order,
    OrderItem,
    OrderStatus,
    PaymentStatus
)


@shop_bp.route("/customer-profile", methods=["GET", "POST"])
@token_required
def customer_profile(payload):

    user = User.query.filter_by(id=int(payload["sub"])).first()

    if not user:
        flash("Customer account not found.", "danger")
        return redirect(url_for("account.login_page"))

    if request.method == "POST":

        first_name = request.form.get("first_name", "").strip()
        middle_name = request.form.get("middle_name", "").strip() or None
        last_name = request.form.get("last_name", "").strip()
        suffix = request.form.get("suffix", "").strip() or None
        gender_value = request.form.get("gender", "").strip()
        email = request.form.get("email", "").strip().lower()
        phone = request.form.get("phone", "").strip() or None

        if not first_name or not last_name or not email or not gender_value:
            flash("Please complete all required fields.", "danger")
            return redirect(url_for("shop.customer_profile"))

        if (
            len(first_name) > 100
            or len(last_name) > 100
            or len(email) > 120
            or (middle_name and len(middle_name) > 100)
            or (suffix and len(suffix) > 100)
            or (phone and len(phone) > 20)
        ):
            flash("One or more fields exceed the allowed length.", "danger")
            return redirect(url_for("shop.customer_profile"))

        try:
            gender = Gender(gender_value)
        except ValueError:
            flash("Invalid gender selection.", "danger")
            return redirect(url_for("shop.customer_profile"))

        existing_email = User.query.filter(
            func.lower(User.email) == email,
            User.id != user.id
        ).first()

        if existing_email:
            flash("This email address is already registered.", "danger")
            return redirect(url_for("shop.customer_profile"))

        try:
            user.first_name = first_name
            user.middle_name = middle_name
            user.last_name = last_name
            user.suffix = suffix
            user.gender = gender
            user.email = email
            user.phone = phone

            db.session.commit()

            flash("Your profile has been updated successfully!", "success")

        except SQLAlchemyError:
            db.session.rollback()
            flash("Unable to update your profile. Please try again.", "danger")

        return redirect(url_for("shop.customer_profile"))

    return render_template(
        "customer/customer_profile.html",
        user=user
    )
    

@shop_bp.route("/customer-addresses/add", methods=["POST"])
@token_required
def add_customer_address(payload):

    user = User.query.filter_by(id=int(payload["sub"])).first()

    if not user:
        flash("Customer account not found.", "danger")
        return redirect(url_for("account.login_page"))

    recipient_name = request.form.get("recipient_name", "").strip()
    phone = request.form.get("phone", "").strip()
    street_address = request.form.get("street_address", "").strip()
    city = request.form.get("city", "").strip()
    province = request.form.get("province", "").strip()
    postal_code = request.form.get("postal_code", "").strip()

    if not all([
        recipient_name,
        phone,
        street_address,
        city,
        province,
        postal_code
    ]):
        flash("Please complete all address fields.", "danger")
        return redirect(url_for("shop.customer_profile"))

    if (
        len(recipient_name) > 100
        or len(phone) > 20
        or len(street_address) > 255
        or len(city) > 100
        or len(province) > 100
        or len(postal_code) > 20
    ):
        flash("One or more address fields exceed the allowed length.", "danger")
        return redirect(url_for("shop.customer_profile"))

    try:

        is_default = not any(
            address.is_default for address in user.addresses
        )

        new_address = Address(
            user_id=user.id,
            recipient_name=recipient_name,
            phone=phone,
            street_address=street_address,
            city=city,
            province=province,
            postal_code=postal_code,
            is_default=is_default
        )

        db.session.add(new_address)
        db.session.commit()

        flash("Delivery address added successfully!", "success")

    except SQLAlchemyError:
        db.session.rollback()
        flash("Unable to add delivery address. Please try again.", "danger")

    return redirect(url_for("shop.customer_profile"))


@shop_bp.route("/customer-addresses/<int:address_id>/edit", methods=["POST"])
@token_required
def edit_customer_address(payload, address_id):

    user = User.query.filter_by(id=int(payload["sub"])).first()

    if not user:
        flash("Customer account not found.", "danger")
        return redirect(url_for("account.login_page"))

    address = Address.query.filter_by(
        id=address_id,
        user_id=user.id
    ).first()

    if not address:
        flash("Address not found.", "danger")
        return redirect(url_for("shop.customer_profile"))

    recipient_name = request.form.get("recipient_name", "").strip()
    phone = request.form.get("phone", "").strip()
    street_address = request.form.get("street_address", "").strip()
    city = request.form.get("city", "").strip()
    province = request.form.get("province", "").strip()
    postal_code = request.form.get("postal_code", "").strip()

    if not all([
        recipient_name,
        phone,
        street_address,
        city,
        province,
        postal_code
    ]):
        flash("Please complete all address fields.", "danger")
        return redirect(url_for("shop.customer_profile"))

    if (
        len(recipient_name) > 100
        or len(phone) > 20
        or len(street_address) > 255
        or len(city) > 100
        or len(province) > 100
        or len(postal_code) > 20
    ):
        flash("One or more address fields exceed the allowed length.", "danger")
        return redirect(url_for("shop.customer_profile"))

    try:
        address.recipient_name = recipient_name
        address.phone = phone
        address.street_address = street_address
        address.city = city
        address.province = province
        address.postal_code = postal_code

        db.session.commit()

        flash("Delivery address updated successfully!", "success")

    except SQLAlchemyError:
        db.session.rollback()
        flash("Unable to update address. Please try again.", "danger")

    return redirect(url_for("shop.customer_profile"))


@shop_bp.route("/customer-addresses/<int:address_id>/delete", methods=["POST"])
@token_required
def delete_customer_address(payload, address_id):

    user = User.query.filter_by(id=int(payload["sub"])).first()

    if not user:
        flash("Customer account not found.", "danger")
        return redirect(url_for("account.login_page"))

    address = Address.query.filter_by(
        id=address_id,
        user_id=user.id
    ).first()

    if not address:
        flash("Address not found.", "danger")
        return redirect(url_for("shop.customer_profile"))

    try:
        was_default = address.is_default

        remaining_addresses = Address.query.filter(
            Address.user_id == user.id,
            Address.id != address.id
        ).order_by(Address.id.asc()).all()

        db.session.delete(address)

        if was_default and remaining_addresses:
            remaining_addresses[0].is_default = True

        db.session.commit()

        flash("Delivery address deleted successfully!", "success")

    except SQLAlchemyError:
        db.session.rollback()
        flash("Unable to delete address. Please try again.", "danger")

    return redirect(url_for("shop.customer_profile"))


@shop_bp.route("/customer-addresses/<int:address_id>/set-default", methods=["POST"])
@token_required
def set_default_customer_address(payload, address_id):

    user = User.query.filter_by(id=int(payload["sub"])).first()

    if not user:
        flash("Customer account not found.", "danger")
        return redirect(url_for("account.login_page"))

    address = Address.query.filter_by(
        id=address_id,
        user_id=user.id
    ).first()

    if not address:
        flash("Address not found.", "danger")
        return redirect(url_for("shop.customer_profile"))

    if address.is_default:
        flash("This address is already your default address.", "info")
        return redirect(url_for("shop.customer_profile"))

    try:
        Address.query.filter_by(
            user_id=user.id
        ).update(
            {"is_default": False},
            synchronize_session=False
        )

        address.is_default = True

        db.session.commit()

        flash("Default delivery address updated successfully!", "success")

    except SQLAlchemyError:
        db.session.rollback()
        flash("Unable to update default address. Please try again.", "danger")

    return redirect(url_for("shop.customer_profile"))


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
