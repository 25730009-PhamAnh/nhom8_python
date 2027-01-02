"""Luồng 2 (REST API): Toàn bộ thao tác dữ liệu đều đi qua /api/..."""

from flask import Blueprint, current_app, jsonify, request
from sqlalchemy import func
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from .models import Level, Question, Topic, db
from .validator import validate_question_data

api_bp = Blueprint("api", __name__, url_prefix="/api")


def _db_error_response(exc: Exception):
    """Trả lỗi DB dễ hiểu kèm hướng dẫn sửa, không làm văng server."""
    return jsonify({
        "error": "Không thể kết nối cơ sở dữ liệu MySQL hoặc chưa tạo bảng.",
        "detail": str(exc),
        "hint": (
            "Kiểm tra: (1) MySQL đang chạy, (2) file quiz_manager/database/connection.json đúng mật khẩu, "
            "(3) đã chạy file quiz_manager/database/schema.sql để tạo bảng."
        ),
    }), 503


@api_bp.before_request
def check_db_config():
    """Chặn sớm nếu chưa có file quiz_manager/database/connection.json."""
    config_error = current_app.config.get("DB_CONFIG_ERROR")
    if config_error:
        return jsonify({
            "error": config_error,
            "hint": "Tạo file quiz_manager/database/connection.json từ quiz_manager/database/connection.example.json rồi khởi động lại chương trình.",
        }), 503


def _escape_like(keyword: str) -> str:
    """Escape ký tự đặc biệt % và _ để tìm chính xác chữ có '___' hoặc '%'."""
    return keyword.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


# =========================================================
# 1. REST API cho CÂU HỎI (/api/questions)
# =========================================================

@api_bp.get("/questions")
def api_list_questions():
    """Lấy danh sách câu hỏi, hỗ trợ lọc theo q, level, topic."""
    try:
        q = request.args.get("q", "").strip()
        level = request.args.get("level", "").strip()
        topic = request.args.get("topic", "").strip()

        query = Question.query
        if level:
            query = query.filter(Question.level == level)
        if topic:
            query = query.filter(Question.topic == topic)
        if q:
            escaped = _escape_like(q)
            query = query.filter(
                Question.question_text.ilike(f"%{escaped}%", escape="\\")
            )

        questions = query.order_by(Question.id.desc()).all()
        total_in_db = Question.query.count()

        return jsonify({
            "items": [item.to_dict() for item in questions],
            "count": len(questions),
            "total_in_db": total_in_db,
        })
    except SQLAlchemyError as exc:
        return _db_error_response(exc)


@api_bp.get("/questions/<int:question_id>")
def api_get_question(question_id: int):
    """Lấy chi tiết 1 câu hỏi theo ID."""
    try:
        question = db.session.get(Question, question_id)
        if not question:
            return jsonify({"error": "Không còn câu hỏi này."}), 404
        return jsonify(question.to_dict())
    except SQLAlchemyError as exc:
        return _db_error_response(exc)


@api_bp.post("/questions")
def api_create_question():
    """Thêm câu hỏi mới."""
    try:
        payload = request.get_json(silent=True) or {}
        valid_levels = [lv.name for lv in Level.query.order_by(Level.name).all()]
        valid_topics = [tp.name for tp in Topic.query.order_by(Topic.name).all()]

        cleaned, errors = validate_question_data(payload, valid_levels, valid_topics)
        if errors:
            return jsonify({"errors": errors}), 400

        # Kiểm tra trùng câu hỏi (không phân biệt hoa thường)
        duplicate = Question.query.filter(
            func.lower(Question.question_text) == cleaned["question_text"].lower()
        ).first()
        if duplicate:
            return jsonify({
                "errors": {"question_text": "Câu hỏi này đã tồn tại trong danh sách."}
            }), 409

        question = Question(**cleaned)
        db.session.add(question)
        db.session.commit()
        return jsonify(question.to_dict()), 201
    except SQLAlchemyError as exc:
        db.session.rollback()
        return _db_error_response(exc)


@api_bp.put("/questions/<int:question_id>")
def api_update_question(question_id: int):
    """Cập nhật câu hỏi đã có."""
    try:
        question = db.session.get(Question, question_id)
        if not question:
            return jsonify({"error": "Không còn câu hỏi này."}), 404

        payload = request.get_json(silent=True) or {}
        valid_levels = [lv.name for lv in Level.query.order_by(Level.name).all()]
        valid_topics = [tp.name for tp in Topic.query.order_by(Topic.name).all()]

        cleaned, errors = validate_question_data(payload, valid_levels, valid_topics)
        if errors:
            return jsonify({"errors": errors}), 400

        # Kiểm tra trùng với câu KHÁC (không báo trùng với chính nó)
        duplicate = Question.query.filter(
            func.lower(Question.question_text) == cleaned["question_text"].lower(),
            Question.id != question_id,
        ).first()
        if duplicate:
            return jsonify({
                "errors": {"question_text": "Câu hỏi này đã tồn tại ở mục khác."}
            }), 409

        for field, value in cleaned.items():
            setattr(question, field, value)

        db.session.commit()
        return jsonify(question.to_dict())
    except SQLAlchemyError as exc:
        db.session.rollback()
        return _db_error_response(exc)


@api_bp.delete("/questions/<int:question_id>")
def api_delete_question(question_id: int):
    """Xóa câu hỏi theo ID."""
    try:
        question = db.session.get(Question, question_id)
        if not question:
            return jsonify({"error": "Không còn câu hỏi này."}), 404

        db.session.delete(question)
        db.session.commit()
        return jsonify({"message": "Đã xóa câu hỏi."})
    except SQLAlchemyError as exc:
        db.session.rollback()
        return _db_error_response(exc)


# =========================================================
# 2. REST API cho CẤP ĐỘ (/api/levels) — Thay đổi linh hoạt
# =========================================================

@api_bp.get("/levels")
def api_list_levels():
    try:
        levels = Level.query.order_by(Level.name).all()
        return jsonify({"items": [lv.to_dict() for lv in levels]})
    except SQLAlchemyError as exc:
        return _db_error_response(exc)


@api_bp.post("/levels")
def api_create_level():
    try:
        name = str((request.get_json(silent=True) or {}).get("name", "")).strip().upper()
        if not name or len(name) > 20:
            return jsonify({"error": "Tên cấp độ từ 1 đến 20 ký tự."}), 400
        if Level.query.filter(func.lower(Level.name) == name.lower()).first():
            return jsonify({"error": "Cấp độ này đã tồn tại."}), 409

        level = Level(name=name)
        db.session.add(level)
        db.session.commit()
        return jsonify(level.to_dict()), 201
    except SQLAlchemyError as exc:
        db.session.rollback()
        return _db_error_response(exc)


@api_bp.put("/levels/<int:level_id>")
def api_update_level(level_id: int):
    try:
        level = db.session.get(Level, level_id)
        if not level:
            return jsonify({"error": "Không tìm thấy cấp độ này."}), 404

        name = str((request.get_json(silent=True) or {}).get("name", "")).strip().upper()
        if not name or len(name) > 20:
            return jsonify({"error": "Tên cấp độ từ 1 đến 20 ký tự."}), 400

        level.name = name
        db.session.commit()
        return jsonify(level.to_dict())
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "Tên cấp độ này đã tồn tại."}), 409
    except SQLAlchemyError as exc:
        db.session.rollback()
        return _db_error_response(exc)


@api_bp.delete("/levels/<int:level_id>")
def api_delete_level(level_id: int):
    try:
        level = db.session.get(Level, level_id)
        if not level:
            return jsonify({"error": "Không tìm thấy cấp độ này."}), 404
        if Question.query.filter_by(level=level.name).first():
            return jsonify({"error": f"Không thể xóa '{level.name}' vì vẫn còn câu hỏi đang dùng."}), 409

        db.session.delete(level)
        db.session.commit()
        return jsonify({"message": "Đã xóa cấp độ."})
    except SQLAlchemyError as exc:
        db.session.rollback()
        return _db_error_response(exc)


# =========================================================
# 3. REST API cho CHỦ ĐỀ (/api/topics) — Thay đổi linh hoạt
# =========================================================

@api_bp.get("/topics")
def api_list_topics():
    try:
        topics = Topic.query.order_by(Topic.name).all()
        return jsonify({"items": [tp.to_dict() for tp in topics]})
    except SQLAlchemyError as exc:
        return _db_error_response(exc)


@api_bp.post("/topics")
def api_create_topic():
    try:
        name = str((request.get_json(silent=True) or {}).get("name", "")).strip().upper()
        if not name or len(name) > 50:
            return jsonify({"error": "Tên chủ đề từ 1 đến 50 ký tự."}), 400
        if Topic.query.filter(func.lower(Topic.name) == name.lower()).first():
            return jsonify({"error": "Chủ đề này đã tồn tại."}), 409

        topic = Topic(name=name)
        db.session.add(topic)
        db.session.commit()
        return jsonify(topic.to_dict()), 201
    except SQLAlchemyError as exc:
        db.session.rollback()
        return _db_error_response(exc)


@api_bp.put("/topics/<int:topic_id>")
def api_update_topic(topic_id: int):
    try:
        topic = db.session.get(Topic, topic_id)
        if not topic:
            return jsonify({"error": "Không tìm thấy chủ đề này."}), 404

        name = str((request.get_json(silent=True) or {}).get("name", "")).strip().upper()
        if not name or len(name) > 50:
            return jsonify({"error": "Tên chủ đề từ 1 đến 50 ký tự."}), 400

        topic.name = name
        db.session.commit()
        return jsonify(topic.to_dict())
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "Tên chủ đề này đã tồn tại."}), 409
    except SQLAlchemyError as exc:
        db.session.rollback()
        return _db_error_response(exc)


@api_bp.delete("/topics/<int:topic_id>")
def api_delete_topic(topic_id: int):
    try:
        topic = db.session.get(Topic, topic_id)
        if not topic:
            return jsonify({"error": "Không tìm thấy chủ đề này."}), 404
        if Question.query.filter_by(topic=topic.name).first():
            return jsonify({"error": f"Không thể xóa '{topic.name}' vì vẫn còn câu hỏi đang dùng."}), 409

        db.session.delete(topic)
        db.session.commit()
        return jsonify({"message": "Đã xóa chủ đề."})
    except SQLAlchemyError as exc:
        db.session.rollback()
        return _db_error_response(exc)
