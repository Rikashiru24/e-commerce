from app.account import account_bp
from flask import request, flash, redirect, url_for, render_template
from utils.email_validator import check_email_validity
from sqlalchemy.exc import IntegrityError
from app.extensions import db
from app.models import User


@account_bp.route("/register", methods=["GET"])
def register_page():
    return render_template("account/register.html")


@account_bp.route("/login", methods=["GET"])
def login_page():
    return render_template("auth/login.html")


@account_bp.route("/register-account", methods=["POST"])
def registration():
    first_name = request.form.get("first-name")
    middle_name = request.form.get("middle-name") or None
    last_name = request.form.get("last-name")
    suffix = request.form.get("suffix") or None
    gender = request.form.get("gender")
    email = request.form.get("email")
    phone = request.form.get("phone")
    password = request.form.get("password")
    is_admin = False

    is_valid, result = check_email_validity(email)
    if not is_valid:
        flash(result, "error")
        return redirect(url_for("account_bp.register_page"))

    if User.query.filter_by(email=email).first():
        flash("An account with that email already exists.", "error")
        return redirect(url_for("account_bp.register_page"))

    new_user = User(
        first_name=first_name,
        middle_name=middle_name,
        last_name=last_name,
        suffix=suffix,
        gender=gender,
        email=email,
        phone=phone,
        password=User.set_password(password=password),
        is_admin=is_admin,
    )

    try:
        db.session.add(new_user)
        db.session.commit()
        flash("Account created successfully! Please log in.", "success")
        return redirect(url_for("account_bp.login_page"))
    except IntegrityError:
        db.session.rollback()
        flash("Database error: Email or phone number may already be in use.", "error")
        return redirect(url_for("account_bp.register_page"))
    except Exception as e:
        db.session.rollback()
        flash("An unexpected error occurred. Please try again.", "error")
        return redirect(url_for("account_bp.register_page"))
