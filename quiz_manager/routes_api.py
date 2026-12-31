"""Luồng 2 (REST API): Lấy danh sách câu hỏi từ MySQL qua Question model."""

from flask import Blueprint, current_app, jsonify
from sqlalchemy.exc import SQLAlchemyError

from .models import Question

api_bp = Blueprint("api", __name__, url_prefix="/api")


def _db_error_response(exc: Exception):
    return jsonify({
        "error": "Không thể kết nối cơ sở dữ liệu MySQL hoặc chưa tạo bảng.",
        "detail": str(exc),
        "hint": (
            "Kiểm tra: (1) MySQL đang chạy, (2) file data/database.json đúng mật khẩu, "
            "(3) đã chạy file quiz_manager/schema.sql để tạo bảng."
        ),
    }), 503


@api_bp.before_request
def check_db_config():
    config_error = current_app.config.get("DB_CONFIG_ERROR")
    if config_error:
        return jsonify({
            "error": config_error,
            "hint": "Tạo file data/database.json từ data/database.example.json rồi khởi động lại chương trình.",
        }), 503


@api_bp.get("/questions")
def api_list_questions():
    """Lấy toàn bộ danh sách câu hỏi bằng SQLAlchemy Question model."""
    try:
        questions = Question.query.order_by(Question.id.desc()).all()
        return jsonify({
            "items": [item.to_dict() for item in questions],
            "count": len(questions),
        })
    except SQLAlchemyError as exc:
        return _db_error_response(exc)
