"""Đọc cấu hình MySQL và mở kết nối."""

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import mysql.connector

ROOT_DIR = Path(__file__).resolve().parents[1]
DB_CONFIG_FILE = ROOT_DIR / "data" / "database.json"
_DATABASE_NAME_RE = re.compile(r"^[A-Za-z0-9_]+$")


@dataclass(frozen=True)
class DatabaseConfig:
    host: str
    port: int
    user: str
    password: str
    database: str


def load_db_config(path: Path = DB_CONFIG_FILE) -> DatabaseConfig:
    """Đọc và kiểm tra cấu hình MySQL từ JSON."""
    if not path.is_file():
        raise FileNotFoundError(
            f"Không tìm thấy {path}. Hãy sao chép "
            "data/database.example.json thành data/database.json rồi điền thông tin MySQL."
        )

    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        raise ValueError(f"Không đọc được {path}: {error}") from error

    if not isinstance(data, dict):
        raise ValueError(f"{path} phải chứa một JSON object.")

    host = data.get("host", "127.0.0.1")
    user = data.get("user", "")
    password = data.get("password", "")
    database = data.get("database", "english_dash")
    port = data.get("port", 3306)

    if not isinstance(host, str) or not host.strip():
        raise ValueError("Trường 'host' trong data/database.json không được để trống.")
    if not isinstance(user, str) or not user.strip():
        raise ValueError("Thiếu tên tài khoản MySQL trong trường 'user' của data/database.json.")
    if not isinstance(password, str):
        raise ValueError("Trường 'password' trong data/database.json phải là chuỗi.")
    if isinstance(port, bool) or not isinstance(port, int) or not 1 <= port <= 65535:
        raise ValueError(f"Cổng MySQL không hợp lệ: {port!r}; hãy dùng số từ 1 đến 65535.")
    if not isinstance(database, str) or not _DATABASE_NAME_RE.fullmatch(database):
        raise ValueError(
            "Tên database không hợp lệ; chỉ dùng chữ cái, chữ số và dấu gạch dưới."
        )

    return DatabaseConfig(
        host=host.strip(),
        port=port,
        user=user.strip(),
        password=password,
        database=database,
    )


def connect(use_database: bool = True, config: DatabaseConfig | None = None) -> Any:
    """Kết nối tới MySQL; bỏ chọn database khi cần tạo database lần đầu."""
    settings = config or load_db_config()
    parameters: dict[str, Any] = {
        "host": settings.host,
        "port": settings.port,
        "user": settings.user,
        "password": settings.password,
        "charset": "utf8mb4",
        "collation": "utf8mb4_unicode_ci",
    }
    if use_database:
        parameters["database"] = settings.database
    return mysql.connector.connect(**parameters)
