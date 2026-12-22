from flask import Flask
from app.config import Config
from app.extensions import db, migrate, csrf


def create_app(test_config=None):
    app = Flask(__name__)

    if test_config is None:
        app.config.from_object(Config)
    else:
        app.config.update(test_config)

    db.init_app(app)
    migrate.init_app(app, db)
    csrf.init_app(app)

    from app import models

    from app.shop import shop_bp
    from app.admin import admin_bp
    from app.auth import auth_bp
    from app.account import account_bp

    app.register_blueprint(shop_bp)
    app.register_blueprint(admin_bp, url_prefix="/admin")
    app.register_blueprint(auth_bp, url_prefix="/auth")
    app.register_blueprint(account_bp, url_prefix="/account")

    return app
