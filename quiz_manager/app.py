"""Khởi tạo ứng dụng Flask, gắn SQLAlchemy và 2 luồng (HTML + REST API)."""

from flask import Flask

from .config import load_database_uri
from .models import db
from .routes_api import api_bp
from .routes_pages import pages_bp


def create_app() -> Flask:
    app = Flask(__name__)

    db_uri, config_error = load_database_uri()
    app.config["DB_CONFIG_ERROR"] = config_error
    app.config["SQLALCHEMY_DATABASE_URI"] = db_uri or "sqlite:///:memory:"
    app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

    db.init_app(app)

    # Đăng ký 2 luồng tách biệt: HTML và REST API
    app.register_blueprint(pages_bp)
    app.register_blueprint(api_bp)

    return app
