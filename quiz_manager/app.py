"""Ứng dụng web Flask quản lý bộ câu hỏi cho game English Dash."""

import os

from flask import Flask, flash, redirect, render_template, request, url_for

from quiz_manager.repository import (
    DuplicateQuestionError,
    count_by_level,
    create_question,
    delete_question,
    get_question,
    list_questions,
    update_question,
)
from quiz_manager.validator import LEVELS, MAX_CHOICE_LEN, MAX_QUESTION_LEN, TOPICS, validate_question

app = Flask(__name__)
# Dùng cho flash message; trang chỉ mở trên 127.0.0.1 nên khoá mặc định cục bộ là đủ
app.secret_key = os.environ.get("QUIZ_MANAGER_SECRET", "english-dash-local-dev")


def _form_context(**extra: object) -> dict[str, object]:
    """Các hằng số dùng chung khi render form thêm/sửa."""
    return {
        "levels": LEVELS,
        "topics": TOPICS,
        "max_question_len": MAX_QUESTION_LEN,
        "max_choice_len": MAX_CHOICE_LEN,
        **extra,
    }


@app.route("/")
def index():
    """Trang danh sách câu hỏi, kèm bộ lọc theo cấp độ, loại và từ khoá."""
    level = request.args.get("level", "").strip().upper()
    topic = request.args.get("topic", "").strip().upper()
    keyword = request.args.get("q", "").strip()

    if level not in LEVELS:
        level = ""
    if topic not in TOPICS:
        topic = ""

    db_error: str | None = None
    questions = []
    counts = {lvl: 0 for lvl in LEVELS}
    try:
        questions = list_questions(level=level, topic=topic, keyword=keyword)
        counts = count_by_level()
    except Exception as err:
        db_error = f"Không kết nối được MySQL ({err}). Hãy kiểm tra dịch vụ MySQL và chạy `python -m quiz_manager.setup_database`."

    return render_template(
        "index.html",
        questions=questions,
        counts=counts,
        total_all=sum(counts.values()),
        levels=LEVELS,
        topics=TOPICS,
        selected_level=level,
        selected_topic=topic,
        keyword=keyword,
        db_error=db_error,
    )


@app.route("/questions/new", methods=["GET", "POST"])
def new_question():
    """Thêm câu hỏi mới."""
    form_data: dict[str, str] = {
        "level": "A1",
        "topic": "GRAMMAR",
        "question": "",
        "choice_1": "",
        "choice_2": "",
        "choice_3": "",
        "choice_4": "",
        "answer": "1",
    }
    errors: list[str] = []

    if request.method == "POST":
        form_data = {k: request.form.get(k, "") for k in form_data}
        cleaned, errors = validate_question(form_data)
        if cleaned is not None:
            try:
                create_question(cleaned)
                flash("Đã thêm câu hỏi mới thành công.", "success")
                return redirect(url_for("index"))
            except DuplicateQuestionError as err:
                errors = [str(err)]
            except Exception as err:
                errors = [f"Lỗi lưu vào MySQL: {err}"]

    return render_template(
        "form.html",
        **_form_context(
            title="Thêm câu hỏi mới",
            submit_label="Lưu câu hỏi",
            form_data=form_data,
            errors=errors,
        ),
    )


@app.route("/questions/<int:qid>/edit", methods=["GET", "POST"])
def edit_question(qid: int):
    """Chỉnh sửa câu hỏi đã có."""
    try:
        existing = get_question(qid)
    except Exception as err:
        flash(f"Lỗi kết nối MySQL: {err}", "error")
        return redirect(url_for("index"))

    if existing is None:
        flash(f"Không tìm thấy câu hỏi #{qid}.", "error")
        return redirect(url_for("index"))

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
    errors: list[str] = []

    if request.method == "POST":
        form_data = {k: request.form.get(k, "") for k in form_data}
        cleaned, errors = validate_question(form_data)
        if cleaned is not None:
            try:
                update_question(qid, cleaned)
                flash(f"Đã cập nhật câu hỏi #{qid}.", "success")
                return redirect(url_for("index"))
            except DuplicateQuestionError as err:
                errors = [str(err)]
            except Exception as err:
                errors = [f"Lỗi cập nhật MySQL: {err}"]

    return render_template(
        "form.html",
        **_form_context(
            title=f"Sửa câu hỏi #{qid}",
            submit_label="Cập nhật",
            form_data=form_data,
            errors=errors,
        ),
    )


@app.route("/questions/<int:qid>/delete", methods=["POST"])
def remove_question(qid: int):
    """Xoá câu hỏi (chỉ nhận POST để tránh xoá nhầm qua đường dẫn)."""
    try:
        if delete_question(qid):
            flash(f"Đã xoá câu hỏi #{qid}.", "success")
        else:
            flash(f"Không tìm thấy câu hỏi #{qid} để xoá.", "error")
    except Exception as err:
        flash(f"Lỗi xoá câu hỏi: {err}", "error")
    return redirect(url_for("index"))
