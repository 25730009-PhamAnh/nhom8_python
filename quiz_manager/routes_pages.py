"""Luồng 1 (HTML): Trang danh sách, thêm và chỉnh sửa câu hỏi."""

from flask import Blueprint, render_template

pages_bp = Blueprint("pages", __name__)


@pages_bp.get("/")
def index_page():
    return render_template("index.html")


@pages_bp.get("/questions/new")
def new_question_page():
    return render_template("form.html", question_id=None)


@pages_bp.get("/questions/<int:question_id>/edit")
def edit_question_page(question_id: int):
    return render_template("form.html", question_id=question_id)
