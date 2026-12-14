from flask import render_template, jsonify
from app.shop import shop_bp
from utils.decorators import token_required
from app.models import User


@shop_bp.route("/", methods=["GET"])
def homepage():
    return render_template("index.html")


@shop_bp.route("/profile", methods=["GET"])
@token_required
def profile(payload):

    user = User.query.filter_by(id=int(payload["sub"])).first()

    if not user:
        return jsonify({"message": "User not found."}), 404

    return (
        jsonify(
            {
                "message": "You are authenticated.",
                "user_id": user.id,
                "first_name": user.first_name,
                "middle_name": user.middle_name,
                "last_name": user.last_name,
                "email": user.email,
                "phone": user.phone,
            }
        ),
        200,
    )
