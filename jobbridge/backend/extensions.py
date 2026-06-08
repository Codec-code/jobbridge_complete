"""
extensions.py
Instantiate Flask extensions here so they can be imported
without creating a circular import with app.py.
"""
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager
from flask_migrate import Migrate
from flask_cors import CORS

db      = SQLAlchemy()
jwt     = JWTManager()
migrate = Migrate()
cors    = CORS()
