
import jwt
from datetime import datetime, timedelta, timezone
from flask import current_app, request, flash, redirect, url_for
from functools import wraps
import uuid


def get_jwt_secret():

    
    secret = current_app.config.get("SECRET_KEY")

    if not secret:
        raise RuntimeError("JWT secret key is not configured.")

    return secret


def create_access_token(user_id, expires_minutes=30):
    now = datetime.now(timezone.utc)

    payload = {
        "sub": str(user_id),
        "iat": now,
        "exp": now + timedelta(minutes=expires_minutes),
        "type": "access",
        "jti": str(uuid.uuid4())
    }

    token = jwt.encode(
        payload,
        get_jwt_secret(),
        algorithm="HS256"
    )

    return token


def verify_access_token(token):
    try:
        payload = jwt.decode(
            token,
            get_jwt_secret(),
            algorithms=["HS256"],
            options={
                "require": ["sub", "iat", "exp", "jti"]
            } 
        )

        if payload.get("type") != "access":
            return None

        return payload

    except jwt.ExpiredSignatureError:
        return None

    except jwt.InvalidTokenError:
        return None
    


def token_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):

        token = request.cookies.get("access_token")

        if not token:
            flash("Please log in to access this page.", "error")
            return redirect(url_for("account.login_page"))

        payload = verify_access_token(token)

        if not payload:
            flash("Your session is invalid or expired. Please log in again.", "error")

            response = redirect(url_for("account.login_page"))
            response.delete_cookie("access_token", path="/")

            return response

        from app.models import TokenBlocklist

        revoked_token = TokenBlocklist.query.filter_by(
            jti=payload["jti"]
        ).first()

        if revoked_token:
            flash("Your session has been revoked. Please log in again.", "error")

            response = redirect(url_for("account.login_page"))
            response.delete_cookie("access_token", path="/")

            return response

        return f(payload, *args, **kwargs)

    return decorated


def admin_required(f):
    @wraps(f)
    @token_required
    def decorated(payload, *args, **kwargs):

        from app.models import User

        user = User.query.filter_by(
            id=int(payload["sub"])
        ).first()

        if not user or not user.is_admin:
            flash(
                "Administrator access is required.",
                "error"
            )
            return redirect(url_for("shop.homepage"))

        return f(payload, *args, **kwargs)

    return decorated

