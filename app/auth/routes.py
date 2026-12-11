from flask import current_app, jsonify, request
from utils.decorators import create_access_token, verify_access_token
from app.auth import auth_bp
from app.models import User

@auth_bp.route('/login', methods=['POST'])
def login():
    email = request.form.get('email')
    password = request.form.get('password')

    user = User.query.filter_by(email=email).first()
    if not user: 
        return jsonify({"message": "Invalid email or password."}), 401
    
    if not user.check_password(password):
        return jsonify({"message": "Invalid email or password."}), 401

    token = create_access_token(user.id)
    
    return jsonify({
            "message": "Login successful.",
            "access_token": token,
            "token_type": "Bearer"
        }), 200
