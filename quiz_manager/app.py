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

<<<<<<< HEAD

def _question_form_response(
    form_data: dict[str, str],
    errors: dict[str, list[str]],
    *,
    title: str,
    action_url: str,
    submit_label: str,
) -> tuple[str, int]:
    return (
        render_template(
            "form.html",
            levels=LEVELS,
            topics=TOPICS,
            max_question_len=MAX_QUESTION_LEN,
            max_choice_len=MAX_CHOICE_LEN,
            form_data=form_data,
            errors=errors,
            title=title,
            action_url=action_url,
            submit_label=submit_label,
        ),
        400 if errors else 200,
    )


@app.route("/")
def index() -> str | tuple[str, int]:
    """Hiện danh sách câu hỏi hoặc hướng dẫn sửa lỗi kết nối database."""
    keyword = request.args.get("q", "").strip()
    level = request.args.get("level", "").strip().upper()
    topic = request.args.get("topic", "").strip().upper()
    if level not in LEVELS:
        level = ""
    if topic not in TOPICS:
        topic = ""

    try:
        questions, total = list_questions(keyword=keyword, level=level, topic=topic)
    except (FileNotFoundError, ValueError, mysql.connector.Error) as error:
        return _database_error_response(error)

    return render_template(
        "index.html",
        questions=questions,
        total=total,
        keyword=keyword,
        selected_level=level,
        selected_topic=topic,
        levels=LEVELS,
        topics=TOPICS,
        has_filters=bool(keyword or level or topic),
    )


@app.route("/questions/new", methods=["GET", "POST"])
def new_question() -> str | tuple[str, int] | Response:
    """Hiện form thêm câu hỏi và lưu câu hợp lệ."""
    form_data = {
        "level": "A1",
        "topic": "GRAMMAR",
        "question": "",
        "choice_1": "",
        "choice_2": "",
        "choice_3": "",
        "choice_4": "",
        "answer": "1",
    }
    errors: dict[str, list[str]] = {}

    if request.method == "POST":
        form_data = {key: request.form.get(key, "") for key in form_data}
        question, errors = validate_question(form_data)
        if question is not None:
            try:
                create_question(question)
            except DuplicateQuestionError as error:
                errors["question"] = [str(error)]
            except (FileNotFoundError, ValueError, mysql.connector.Error) as error:
                return _database_error_response(error)
            else:
                return redirect(url_for("index"))

    return _question_form_response(
        form_data,
        errors,
        title="Thêm câu hỏi",
        action_url=url_for("new_question"),
        submit_label="Lưu",
    )


@app.route("/questions/<int:question_id>/edit", methods=["GET", "POST"])
def edit_question(question_id: int) -> str | tuple[str, int] | Response:
    """Hiện và lưu form sửa câu hỏi."""
    try:
        existing = get_question(question_id)
    except (FileNotFoundError, ValueError, mysql.connector.Error) as error:
        return _database_error_response(error)
    if existing is None:
        return _missing_question_response()

    form_data = {
        "level": existing["level"],
        "topic": existing["topic"],
        "question": existing["question"],
        "choice_1": existing["choice_1"],
        "choice_2": existing["choice_2"],
        "choice_3": existing["choice_3"],
        "choice_4": existing["choice_4"],
        "answer": str(existing["answer"]),
    }
    errors: dict[str, list[str]] = {}

    if request.method == "POST":
        form_data = {key: request.form.get(key, "") for key in form_data}
        question, errors = validate_question(form_data)
        if question is not None:
            try:
                updated = update_question(question_id, question)
            except DuplicateQuestionError as error:
                errors["question"] = [str(error)]
            except (FileNotFoundError, ValueError, mysql.connector.Error) as error:
                return _database_error_response(error)
            else:
                if not updated:
                    return _missing_question_response()
                return redirect(url_for("index"))

    return _question_form_response(
        form_data,
        errors,
        title="Sửa câu hỏi",
        action_url=url_for("edit_question", question_id=question_id),
        submit_label="Lưu",
    )


@app.route("/questions/<int:question_id>/delete", methods=["POST"])
def remove_question(question_id: int) -> str | tuple[str, int] | Response:
    """Xoá câu hỏi sau khi người dùng xác nhận ở giao diện."""
    try:
        deleted = delete_question(question_id)
    except (FileNotFoundError, ValueError, mysql.connector.Error) as error:
        return _database_error_response(error)
    if not deleted:
        return _missing_question_response()
    return redirect(url_for("index"))
=======
    return app
>>>>>>> origin/39-quiz-manager-edit-delete-question
