"""Trang web chỉ đọc danh sách câu hỏi."""

import mysql.connector
from flask import Flask, Response, redirect, render_template, request, url_for

from quiz_manager.repository import (
    DuplicateQuestionError,
    create_question,
    list_questions,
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


@app.route("/")
def index() -> str | tuple[str, int]:
    """Hiện danh sách câu hỏi hoặc hướng dẫn sửa lỗi kết nối database."""
    try:
        questions, total = list_questions()
    except (FileNotFoundError, ValueError, mysql.connector.Error) as error:
        return _database_error_response(error)

    return render_template("index.html", questions=questions, total=total)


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

    return render_template(
        "form.html",
        levels=LEVELS,
        topics=TOPICS,
        max_question_len=MAX_QUESTION_LEN,
        max_choice_len=MAX_CHOICE_LEN,
        form_data=form_data,
        errors=errors,
    ), 400 if errors else 200
