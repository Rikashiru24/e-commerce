from flask import (
    jsonify,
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
