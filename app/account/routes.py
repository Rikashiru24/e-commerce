
from flask import render_template, redirect, url_for, flash, request
from app.account import account_bp
from app.models import User, Address, Gender
from app.extensions import db
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from utils.decorators import token_required
from utils.email_validator import check_email_validity
from utils.phone_validator import PH_MOBILE_ERROR, parse_ph_mobile, stored_ph_mobile_digits


account_bp.add_app_template_filter(stored_ph_mobile_digits, "ph_mobile_digits")


# =========================================
# REGISTRATION
# =========================================

@account_bp.route("/register", methods=["GET"])
def register_page():
    return render_template("account/register.html")


@account_bp.route("/register-account", methods=["POST"])
def registration():
    first_name = request.form.get("first-name", "").strip()
    middle_name = request.form.get("middle-name", "").strip() or None
    last_name = request.form.get("last-name", "").strip()
    suffix = request.form.get("suffix", "").strip() or None
    gender_value = request.form.get("gender", "").strip()
    email = request.form.get("email", "").strip().lower()
    phone = parse_ph_mobile(request.form.get("phone", "").strip())
    password = request.form.get("password", "")
    confirm_password = request.form.get("confirm_password", "")

    if not all((
        first_name,
        last_name,
        gender_value,
        email,
        password.strip(),
        confirm_password.strip(),
    )):
        flash("Please complete all required fields.", "error")
        return redirect(url_for("account.register_page"))

    if (
        len(first_name) > 100
        or len(last_name) > 100
        or len(email) > 120
        or (middle_name and len(middle_name) > 100)
        or (suffix and len(suffix) > 100)
    ):
        flash("One or more fields exceed the allowed length.", "error")
        return redirect(url_for("account.register_page"))

    if len(password) < 8 or len(password) > 128:
        flash("Password must be between 8 and 128 characters.", "error")
        return redirect(url_for("account.register_page"))

    if password != confirm_password:
        flash("Passwords do not match.", "error")
        return redirect(url_for("account.register_page"))

    if phone is None:
        flash(PH_MOBILE_ERROR, "error")
        return redirect(url_for("account.register_page"))

    try:
        gender = Gender(gender_value)
    except ValueError:
        flash("Invalid gender selection.", "error")
        return redirect(url_for("account.register_page"))

    is_valid, result = check_email_validity(email)
    if not is_valid:
        flash(result, "error")
        return redirect(url_for("account.register_page"))

    email = result.lower()

    if User.query.filter(func.lower(User.email) == email).first():
        flash("An account with that email already exists.", "error")
        return redirect(url_for("account.register_page"))

    new_user = User(
        first_name=first_name,
        middle_name=middle_name,
        last_name=last_name,
        suffix=suffix,
        gender=gender,
        email=email,
        phone=phone,
        is_admin=False,
    )
    new_user.set_password(password=password)

    try:
        db.session.add(new_user)
        db.session.commit()
        flash("Account created successfully! Please log in.", "success")
        return redirect(url_for("account.login_page"))

    except IntegrityError:
        db.session.rollback()
        flash("Database error: Email or phone number may already be in use.", "error")
        return redirect(url_for("account.register_page"))

    except SQLAlchemyError:
        db.session.rollback()
        flash("An unexpected database error occurred. Please try again.", "error")
        return redirect(url_for("account.register_page"))


# =========================================
# LOGIN PAGE
# =========================================

@account_bp.route("/login", methods=["GET"])
def login_page():
    return render_template("auth/login.html")


# =========================================
# ACCOUNT SETTINGS
# =========================================

@account_bp.route("/settings", methods=["GET", "POST"])
@token_required
def account_settings(payload):

    user = User.query.filter_by(id=int(payload["sub"])).first()

    if not user:
        flash("Customer account not found.", "danger")
        return redirect(url_for("account.login_page"))

    if request.method == "POST":

        current_password = request.form.get("current_password", "")
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        if not all((
            current_password.strip(),
            new_password.strip(),
            confirm_password.strip(),
        )):
            flash("Please complete all password fields.", "danger")
            return redirect(url_for("account.account_settings"))

        if not user.check_password(current_password):
            flash("Your current password is incorrect.", "danger")
            return redirect(url_for("account.account_settings"))

        if len(new_password) < 8:
            flash("Your new password must contain at least 8 characters.", "danger")
            return redirect(url_for("account.account_settings"))

        if len(new_password) > 128:
            flash("Your new password must not exceed 128 characters.", "danger")
            return redirect(url_for("account.account_settings"))

        if new_password != confirm_password:
            flash("New password and confirmation do not match.", "danger")
            return redirect(url_for("account.account_settings"))

        if user.check_password(new_password):
            flash("Please choose a different password.", "danger")
            return redirect(url_for("account.account_settings"))

        try:
            user.set_password(new_password)
            db.session.commit()

            flash("Your password has been updated successfully!", "success")

        except SQLAlchemyError:
            db.session.rollback()
            flash("Unable to update your password. Please try again.", "danger")

        return redirect(url_for("account.account_settings"))

    return render_template(
        "customer/account_settings.html",
        user=user
    )


# =========================================
# CUSTOMER PROFILE
# =========================================

@account_bp.route("/customer-profile", methods=["GET", "POST"])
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
        phone_value = request.form.get("phone", "").strip()

        if not first_name or not last_name or not email or not gender_value:
            flash("Please complete all required fields.", "danger")
            return redirect(url_for("account.customer_profile"))

        if (
            len(first_name) > 100
            or len(last_name) > 100
            or len(email) > 120
            or (middle_name and len(middle_name) > 100)
            or (suffix and len(suffix) > 100)
        ):
            flash("One or more fields exceed the allowed length.", "danger")
            return redirect(url_for("account.customer_profile"))

        phone = parse_ph_mobile(phone_value)
        if phone_value and phone is None:
            flash(PH_MOBILE_ERROR, "danger")
            return redirect(url_for("account.customer_profile"))

        if not phone_value and user.phone and not stored_ph_mobile_digits(user.phone):
            phone = user.phone

        try:
            gender = Gender(gender_value)
        except ValueError:
            flash("Invalid gender selection.", "danger")
            return redirect(url_for("account.customer_profile"))
        
        is_valid, result = check_email_validity(email)
        if not is_valid:
            flash(result, "danger")
            return redirect(url_for("account.customer_profile"))
        email = result.lower()


        existing_email = User.query.filter(
            func.lower(User.email) == email,
            User.id != user.id
        ).first()

        if existing_email:
            flash("This email address is already registered.", "danger")
            return redirect(url_for("account.customer_profile"))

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

        return redirect(url_for("account.customer_profile"))

    return render_template(
        "customer/customer_profile.html",
        user=user
    )


# =========================================
# ADD CUSTOMER ADDRESS
# =========================================

@account_bp.route("/customer-addresses/add", methods=["POST"])
@token_required
def add_customer_address(payload):

    user = User.query.filter_by(id=int(payload["sub"])).first()

    if not user:
        flash("Customer account not found.", "danger")
        return redirect(url_for("account.login_page"))

    recipient_name = request.form.get("recipient_name", "").strip()
    phone_value = request.form.get("phone", "").strip()
    street_address = request.form.get("street_address", "").strip()
    city = request.form.get("city", "").strip()
    province = request.form.get("province", "").strip()
    postal_code = request.form.get("postal_code", "").strip()

    if not all([
        recipient_name,
        phone_value,
        street_address,
        city,
        province,
        postal_code
    ]):
        flash("Please complete all address fields.", "danger")
        return redirect(url_for("account.customer_profile"))

    if (
        len(recipient_name) > 100
        or len(street_address) > 255
        or len(city) > 100
        or len(province) > 100
        or len(postal_code) > 20
    ):
        flash("One or more address fields exceed the allowed length.", "danger")
        return redirect(url_for("account.customer_profile"))

    phone = parse_ph_mobile(phone_value)
    if phone is None:
        flash(PH_MOBILE_ERROR, "danger")
        return redirect(url_for("account.customer_profile"))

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

    return redirect(url_for("account.customer_profile"))


# =========================================
# EDIT CUSTOMER ADDRESS
# =========================================

@account_bp.route("/customer-addresses/<int:address_id>/edit", methods=["POST"])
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
        return redirect(url_for("account.customer_profile"))

    recipient_name = request.form.get("recipient_name", "").strip()
    phone_value = request.form.get("phone", "").strip()
    street_address = request.form.get("street_address", "").strip()
    city = request.form.get("city", "").strip()
    province = request.form.get("province", "").strip()
    postal_code = request.form.get("postal_code", "").strip()

    if not all([
        recipient_name,
        phone_value,
        street_address,
        city,
        province,
        postal_code
    ]):
        flash("Please complete all address fields.", "danger")
        return redirect(url_for("account.customer_profile"))

    if (
        len(recipient_name) > 100
        or len(street_address) > 255
        or len(city) > 100
        or len(province) > 100
        or len(postal_code) > 20
    ):
        flash("One or more address fields exceed the allowed length.", "danger")
        return redirect(url_for("account.customer_profile"))

    phone = parse_ph_mobile(phone_value)
    if phone is None:
        flash(PH_MOBILE_ERROR, "danger")
        return redirect(url_for("account.customer_profile"))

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

    return redirect(url_for("account.customer_profile"))


# =========================================
# DELETE CUSTOMER ADDRESS
# =========================================

@account_bp.route("/customer-addresses/<int:address_id>/delete", methods=["POST"])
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
        return redirect(url_for("account.customer_profile"))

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

    return redirect(url_for("account.customer_profile"))


# =========================================
# SET DEFAULT CUSTOMER ADDRESS
# =========================================

@account_bp.route("/customer-addresses/<int:address_id>/set-default", methods=["POST"])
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
        return redirect(url_for("account.customer_profile"))

    if address.is_default:
        flash("This address is already your default address.", "info")
        return redirect(url_for("account.customer_profile"))

    try:
        for saved_address in user.addresses:
            saved_address.is_default = saved_address.id == address.id

        db.session.commit()

        flash("Default delivery address updated successfully!", "success")

    except SQLAlchemyError:
        db.session.rollback()
        flash("Unable to update default address. Please try again.", "danger")

    return redirect(url_for("account.customer_profile"))
