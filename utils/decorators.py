
import jwt
from datetime import datetime, timedelta, timezone
from flask import current_app, request, jsonify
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
        auth_header = request.headers.get('Authorization')

        if not auth_header:
            return jsonify({"message": "Authorization header is missing."}), 401
        parts = auth_header.split()
        if len(parts) != 2 or parts[0].lower() != "bearer":
            return jsonify({"message": "Invalid authorization header format."}), 401    
        token = parts[1]
        
        payload = verify_access_token(token)
        if not payload:
            return jsonify({"message": "Invalid or expired token."}), 401

        return f(payload, *args, **kwargs)
    return decorated