"""Trang web chỉ đọc danh sách câu hỏi."""

import mysql.connector
from flask import Flask, render_template

from quiz_manager.repository import list_questions

app = Flask(__name__)


@app.route("/")
def index() -> str | tuple[str, int]:
    """Hiện danh sách câu hỏi hoặc hướng dẫn sửa lỗi kết nối database."""
    try:
        questions, total = list_questions()
    except FileNotFoundError as error:
        return (
            render_template(
                "error.html",
                message="Chưa có file cấu hình data/database.json.",
                detail=str(error),
                guidance=(
                    "Sao chép data/database.example.json thành data/database.json, "
                    "điền thông tin MySQL rồi chạy lại trang."
                ),
                setup_command=None,
            ),
            503,
        )
    except ValueError as error:
        return (
            render_template(
                "error.html",
                message="Cấu hình MySQL chưa hợp lệ.",
                detail=str(error),
                guidance="Kiểm tra host, port, user, password và database trong data/database.json.",
                setup_command=None,
            ),
            503,
        )
    except mysql.connector.Error as error:
        return (
            render_template(
                "error.html",
                message="Không kết nối được MySQL hoặc chưa có bảng questions.",
                detail=str(error),
                guidance="Kiểm tra MySQL đang chạy và thông tin kết nối trong data/database.json.",
                setup_command="python -m quiz_manager.setup_database",
            ),
            503,
        )

    return render_template("index.html", questions=questions, total=total)
