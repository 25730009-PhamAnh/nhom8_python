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
    # Kiểm tra kết nối cũ trước khi dùng, để MySQL có khởi động lại thì lần gọi kế tiếp vẫn chạy
    app.config["SQLALCHEMY_ENGINE_OPTIONS"] = {"pool_pre_ping": True}

    db.init_app(app)

    # Đăng ký 2 luồng tách biệt: HTML và REST API
    app.register_blueprint(pages_bp)
    app.register_blueprint(api_bp)

    return app
