
from flask import render_template, redirect, url_for, flash, request
from app.shop import shop_bp
from app.models import User, TokenBlocklist
from utils.decorators import token_required, verify_access_token



@shop_bp.route("/", methods=["GET"])
def homepage():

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

    return render_template(
        "index.html",
        user=user
    )


@shop_bp.route("/customer-profile", methods=["GET"])
@token_required
def customer_profile(payload):

    user = User.query.filter_by(
        id=int(payload["sub"])
    ).first()

    if not user:
        flash("Customer account not found.", "error")
        return redirect(url_for("account.login_page"))

    return render_template(
        "customer/customer_profile.html",
        user=user
    )
