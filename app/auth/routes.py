from datetime import datetime, timezone
from flask import (
    current_app,
    request,
    render_template,
    make_response,
    redirect,
    url_for,
    flash,
)

from app.auth import auth_bp
from app.extensions import db
from app.models import User, TokenBlocklist

from utils.decorators import create_access_token, token_required


@auth_bp.route("/login", methods=["POST"])
def login():
    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")
    remember = request.form.get("remember") == "1"

    if not email or not password.strip():
        flash("Enter your email and password.", "danger")
        return render_template("auth/login.html"), 401

    user = User.query.filter_by(email=email).first()

    if not user or not user.check_password(password):
        flash("Invalid email or password.", "danger")
        return render_template("auth/login.html"), 401

    expires_minutes = 60 * 24 * 7 if remember else 30
    token = create_access_token(user.id, expires_minutes=expires_minutes)

    if user.is_admin:
        response = make_response(redirect(url_for("admin.admin_dashboard")))
    else:
        response = make_response(redirect(url_for("shop.homepage")))

    cookie_kwargs = {
        "httponly": True,
        "samesite": "Lax",
        "secure": request.is_secure or current_app.config.get("SESSION_COOKIE_SECURE", False),
        "path": "/",
    }
    if remember:
        cookie_kwargs["max_age"] = expires_minutes * 60

    response.set_cookie("access_token", token, **cookie_kwargs)
    return response


@auth_bp.route("/logout", methods=["POST"])
@token_required
def logout(payload):
    jti = payload.get("jti")

    if not jti:
        flash("Invalid authentication token.", "danger")
        response = make_response(redirect(url_for("account.login_page")))
        response.delete_cookie("access_token", path="/")
        return response

    try:
        revoked_token = TokenBlocklist.query.filter_by(jti=jti).first()

        if not revoked_token:
            revoked_token = TokenBlocklist(
                jti=jti,
                revoked_at=datetime.now(timezone.utc),
            )
            db.session.add(revoked_token)
            db.session.commit()

        flash("You have successfully logged out.", "success")
        response = make_response(redirect(url_for("shop.homepage")))
        response.delete_cookie("access_token", path="/")
        return response

    except Exception:
        db.session.rollback()
        current_app.logger.exception("JWT LOGOUT FAILED")
        flash("Unable to complete logout. Please try again.", "error")
        response = make_response(redirect(url_for("shop.homepage")))
        response.delete_cookie("access_token", path="/")
        return response
