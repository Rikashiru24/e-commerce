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

    return app
