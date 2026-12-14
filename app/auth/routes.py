
from flask import (
    current_app,
    request,
    make_response,
    redirect,
    url_for,
    flash
)

from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from app.auth import auth_bp
from app.extensions import db
from app.models import User, TokenBlocklist

from utils.decorators import create_access_token, token_required


from flask import (
    request,
    render_template,
    make_response,
    redirect,
    url_for,
    flash,
)
from utils.decorators import create_access_token
from app.auth import auth_bp
from app.models import User


@auth_bp.route("/login", methods=["POST"])
def login():
    email = request.form.get("email")
    password = request.form.get("password")

    user = User.query.filter_by(email=email).first()
    if not user or not user.check_password(password):
        flash("Invalid email or password.", "danger")
        return render_template("auth/login.html"), 401

    token = create_access_token(user.id)

    if user.is_admin:
        response = make_response(redirect(url_for("admin_portal.html")))
    else:
        response = make_response(redirect(url_for("customer_portal.html")))

    response.set_cookie(
        "access_token", token, httponly=True, samesite="Lax", secure=False
    )

    return response


@auth_bp.route("/logout", methods=["POST"])
@token_required
def logout(payload):

    jti = payload.get("jti")

    if not jti:
        flash("Invalid authentication token.", "error")
        return redirect(url_for("account.login_page"))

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

    except Exception:
        current_app.logger.exception("JWT LOGOUT FAILED")

    db.session.rollback()

    flash(
        "Unable to complete logout. Please try again.",
        "error"
    )

    return redirect(url_for("shop.homepage"))
