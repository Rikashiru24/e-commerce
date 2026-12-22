from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_wtf.csrf import CSRFProtect

migrate = Migrate()
db = SQLAlchemy()
csrf = CSRFProtect()
