"""Lấy địa chỉ MySQL cho Flask, kèm lời báo lỗi để hiện trên trang web."""

from sqlalchemy import URL

from .database.connection import load_connection_url


def load_database_uri() -> tuple[URL | None, str | None]:
    """Trả về (địa chỉ, lời báo lỗi). Không văng lỗi nếu file kết nối thiếu hoặc sai."""
    try:
        return load_connection_url(), None
    except FileNotFoundError:
        return None, (
            "Chưa có file cấu hình quiz_manager/database/connection.json. "
            "Hãy sao chép quiz_manager/database/connection.example.json thành quiz_manager/database/connection.json "
            "rồi điền thông tin MySQL của máy bạn."
        )
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return None, f"File quiz_manager/database/connection.json không hợp lệ ({exc}). Hãy kiểm tra lại theo file mẫu."
