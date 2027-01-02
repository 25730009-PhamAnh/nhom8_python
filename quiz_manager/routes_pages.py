"""Luồng 1 (HTML): một trang duy nhất, dữ liệu do JavaScript trong static/ lấy từ API."""

from flask import Blueprint, render_template

pages_bp = Blueprint("pages", __name__)


@pages_bp.get("/")
def index_page():
    return render_template("index.html")
