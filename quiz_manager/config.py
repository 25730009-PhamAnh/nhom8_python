"""Đọc cấu hình kết nối MySQL từ file data/connection.json."""

import json
from pathlib import Path
from urllib.parse import quote

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DB_CONFIG_PATH = PROJECT_ROOT / "data" / "connection.json"


def load_database_uri() -> tuple[str | None, str | None]:
    """Trả về (sqlalchemy_uri, error_message). Không văng lỗi nếu thiếu file."""
    if not DB_CONFIG_PATH.exists():
        return None, (
            "Chưa có file cấu hình data/connection.json. "
            "Hãy sao chép data/connection.example.json thành data/connection.json "
            "rồi điền thông tin MySQL của máy bạn."
        )

    try:
        # utf-8-sig đọc được cả file có BOM (hay gặp trên Windows)
        cfg = json.loads(DB_CONFIG_PATH.read_text(encoding="utf-8-sig"))
        host = cfg["host"]
        port = cfg.get("port", 3306)
        user = quote(str(cfg["user"]), safe="")
        password = quote(str(cfg["password"]), safe="")
        database = cfg["database"]
    except (json.JSONDecodeError, KeyError) as exc:
        return None, f"File data/connection.json không hợp lệ ({exc}). Hãy kiểm tra lại theo file mẫu."

    uri = f"mysql+mysqlconnector://{user}:{password}@{host}:{port}/{database}"
    return uri, None
