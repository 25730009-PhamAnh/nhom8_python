"""Đọc cấu hình kết nối từ data/database.json và mở kết nối tới MySQL."""

import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import mysql.connector

ROOT_DIR = Path(__file__).resolve().parents[1]
DB_CONFIG_FILE = ROOT_DIR / "data" / "database.json"
_DB_NAME_RE = re.compile(r"^[A-Za-z0-9_]+$")


@dataclass(frozen=True)
class DatabaseConfig:
    host: str
    port: int
    user: str
    password: str
    database: str


def load_db_config(path: Path = DB_CONFIG_FILE) -> DatabaseConfig:
    """Đọc cấu hình MySQL từ file JSON. Ném FileNotFoundError hoặc ValueError nếu thiếu/sai."""
    if not path.is_file():
        raise FileNotFoundError(
            f"Không tìm thấy {path}. Hãy sao chép data/database.example.json thành data/database.json "
            "rồi điền tài khoản MySQL của máy."
        )
    try:
        with open(path, encoding="utf-8-sig") as file:
            data = json.load(file)
    except (OSError, ValueError) as err:
        raise ValueError(f"Không đọc được {path.name}: {err}") from err

    if not isinstance(data, dict):
        raise ValueError(f"{path.name} phải là một JSON object {{...}}.")

    host = str(data.get("host", "127.0.0.1")).strip()
    user = str(data.get("user", "")).strip()
    password = "" if data.get("password") is None else str(data.get("password"))
    database = str(data.get("database", "english_dash")).strip()

    raw_port = data.get("port", 3306)
    if isinstance(raw_port, bool) or not isinstance(raw_port, int) or not (1 <= raw_port <= 65535):
        raise ValueError(f"Cổng MySQL không hợp lệ: {raw_port!r}")
    if not host or not user:
        raise ValueError("Thiếu 'host' hoặc 'user' trong data/database.json.")
    if not _DB_NAME_RE.match(database):
        raise ValueError(f"Tên database không hợp lệ (chỉ gồm chữ, số và dấu _): {database!r}")

    return DatabaseConfig(
        host=host,
        port=raw_port,
        user=user,
        password=password,
        database=database,
    )


def connect(use_database: bool = True, config: DatabaseConfig | None = None) -> Any:
    """Mở một kết nối mới tới MySQL.

    Đặt `use_database=False` khi cần chạy `CREATE DATABASE` lúc database chưa tồn tại.
    """
    cfg = config or load_db_config()
    params: dict[str, Any] = {
        "host": cfg.host,
        "port": cfg.port,
        "user": cfg.user,
        "password": cfg.password,
        "charset": "utf8mb4",
        "collation": "utf8mb4_unicode_ci",
    }
    if use_database:
        params["database"] = cfg.database
    return mysql.connector.connect(**params)
