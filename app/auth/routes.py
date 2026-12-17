
from flask import (
    current_app,
    request,
    render_template,
    make_response,
    redirect,
    url_for,
    flash,
)

from datetime import datetime
from zoneinfo import ZoneInfo

from app.auth import auth_bp
from app.extensions import db
from app.models import User, TokenBlocklist

from utils.decorators import create_access_token, token_required


# =========================================
# LOGIN
# =========================================

@auth_bp.route("/login", methods=["POST"])
def login():

    email = request.form.get("email", "").strip().lower()
    password = request.form.get("password", "")

    user = User.query.filter_by(email=email).first()

    if not user or not user.check_password(password):
        flash("Invalid email or password.", "danger")
        return render_template("auth/login.html"), 401

    token = create_access_token(user.id)

    if user.is_admin:
        response = make_response(
        redirect(url_for("admin.admin_dashboard"))
    )
    else:
        response = make_response(
        redirect(url_for("shop.homepage"))
    )

    response.set_cookie(
        "access_token",
        token,
        httponly=True,
        samesite="Lax",
        secure=False
    )

    return response


# =========================================
# LOGOUT
# =========================================

@auth_bp.route("/logout", methods=["POST"])
@token_required
def logout(payload):

    jti = payload.get("jti")

    if not jti:
        flash("Invalid authentication token.", "danger")

        response = make_response(
            redirect(url_for("account.login_page"))
        )

        response.delete_cookie("access_token")
        return response

    try:

        revoked_token = TokenBlocklist.query.filter_by(
            jti=jti
        ).first()

        if not revoked_token:

            revoked_token = TokenBlocklist(
                jti=jti,
                revoked_at=datetime.now(
                    ZoneInfo("Asia/Manila")
                ).replace(tzinfo=None)
            )

            db.session.add(revoked_token)
            db.session.commit()

        flash("You have successfully logged out.", "success")

        response = make_response(
            redirect(url_for("shop.homepage"))
        )

        response.delete_cookie("access_token")

        return response

    except Exception:

        db.session.rollback()

        current_app.logger.exception("JWT LOGOUT FAILED")

        flash("Unable to complete logout. Please try again.", "error")

        response = make_response(
            redirect(url_for("shop.homepage"))
        )

        response.delete_cookie("access_token")

        return response
