"""Luồng 1 (HTML): Trang danh sách câu hỏi."""

from flask import Blueprint, render_template

pages_bp = Blueprint("pages", __name__)


@pages_bp.get("/")
def index_page():
    return render_template("index.html")
