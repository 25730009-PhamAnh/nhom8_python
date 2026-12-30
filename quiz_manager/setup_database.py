"""Create the configured database and questions table from schema.sql."""

import sys
from pathlib import Path

import mysql.connector

from quiz_manager.db import connect, load_db_config

SCHEMA_FILE = Path(__file__).with_name("schema.sql")


def setup_database() -> None:
    config = load_db_config()
    schema = SCHEMA_FILE.read_text(encoding="utf-8").replace(
        "english_dash", config.database
    )
    connection = connect(use_database=False, config=config)
    try:
        cursor = connection.cursor()
        try:
            for statement in schema.split(";"):
                if statement.strip():
                    cursor.execute(statement)
            connection.commit()
        except mysql.connector.Error:
            connection.rollback()
            raise
        finally:
            cursor.close()
    finally:
        connection.close()
    print(f"Đã khởi tạo database `{config.database}` và bảng questions.")


def main() -> int:
    try:
        setup_database()
    except (OSError, ValueError, mysql.connector.Error) as error:
        print(f"Lỗi khởi tạo database: {error}", file=sys.stderr)
        print(
            "Cách khắc phục: kiểm tra data/database.json, đảm bảo MySQL đang chạy "
            "và tài khoản có quyền tạo database.",
            file=sys.stderr,
        )
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
