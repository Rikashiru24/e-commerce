from flask import Flask
from dotenv import load_dotenv
import os
from app.config import Config
from app.extensions import db, migrate


def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    db.__init__(app)
    migrate.__init__(app, db)

    from app import models

    from app.admin import admin_bp
    from app.auth import auth_bp
    from app.account import account_bp
    from app.shop import shop_bp

    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(account_bp, url_prefix="/account")
    app.register_blueprint(shop_bp, url_prefix="/shop")

    return app
