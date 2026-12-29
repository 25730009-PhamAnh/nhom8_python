"""Trang web quản lý câu hỏi."""

import mysql.connector
from flask import Flask, Response, redirect, render_template, request, url_for

from quiz_manager.repository import (
    DuplicateQuestionError,
    create_question,
    delete_question,
    get_question,
    list_questions,
    update_question,
)
from quiz_manager.validator import (
    LEVELS,
    MAX_CHOICE_LEN,
    MAX_QUESTION_LEN,
    TOPICS,
    validate_question,
)

app = Flask(__name__)


def _database_error_response(
    error: FileNotFoundError | ValueError | mysql.connector.Error,
) -> tuple[str, int]:
    if isinstance(error, FileNotFoundError):
        message = "Chưa có file cấu hình data/database.json."
        guidance = (
            "Sao chép data/database.example.json thành data/database.json, "
            "điền thông tin MySQL rồi chạy lại trang."
        )
        setup_command = None
    elif isinstance(error, ValueError):
        message = "Cấu hình MySQL chưa hợp lệ."
        guidance = "Kiểm tra host, port, user, password và database trong data/database.json."
        setup_command = None
    else:
        message = "Không kết nối được MySQL hoặc chưa có bảng questions."
        guidance = "Kiểm tra MySQL đang chạy và thông tin kết nối trong data/database.json."
        setup_command = "python -m quiz_manager.setup_database"

    return (
        render_template(
            "error.html",
            message=message,
            detail=str(error),
            guidance=guidance,
            setup_command=setup_command,
        ),
        503,
    )


def _missing_question_response() -> tuple[str, int]:
    return (
        render_template(
            "error.html",
            message="Không còn câu này.",
            detail="Câu hỏi có thể đã bị xoá ở một tab khác.",
            guidance="Quay lại danh sách để tải lại dữ liệu mới nhất.",
            setup_command=None,
        ),
        404,
    )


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
