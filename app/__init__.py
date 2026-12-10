from flask import Flask
from dotenv import load_dotenv
import os
from app.config import Config
from app.extensions import db, migrate


def create_app(config=Config):
    app = Flask(__name__)
    db.__init__(app)
    migrate.__init__(app, db)

    return app
