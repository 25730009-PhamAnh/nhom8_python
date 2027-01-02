"""Thông tin kết nối MySQL, đọc từ quiz_manager/database/connection.json."""

import json
from pathlib import Path

from sqlalchemy import URL

CONNECTION_FILE = Path(__file__).resolve().parent / "connection.json"
DEFAULT_PORT = 3306


def load_connection_url() -> URL:
    """Đọc file kết nối thành địa chỉ MySQL. File thiếu hoặc sai thì ném lỗi, nơi gọi tự báo cho người dùng."""
    # utf-8-sig đọc được cả file có BOM (hay gặp trên Windows)
    settings = json.loads(CONNECTION_FILE.read_text(encoding="utf-8-sig"))
    return URL.create(
        "mysql+mysqlconnector",
        username=str(settings["user"]),
        password=str(settings["password"]),
        host=settings["host"],
        port=settings.get("port", DEFAULT_PORT),
        database=settings["database"],
    )
