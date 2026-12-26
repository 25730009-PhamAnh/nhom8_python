"""Khởi tạo database, bảng `questions` và nạp câu hỏi ban đầu từ data/quiz/questions.json.

Chạy từ thư mục gốc repo:
    python -m quiz_manager.setup_database

Chỉ nạp câu hỏi mẫu khi bảng đang trống, nên chạy lại nhiều lần không bị trùng
và không làm mất các câu đã thêm hoặc chỉnh sửa trên web.
"""

import json
import sys
from pathlib import Path

from quiz_manager.db import ROOT_DIR, connect, load_db_config
from quiz_manager.validator import validate_question

SEED_FILE = ROOT_DIR / "data" / "quiz" / "questions.json"

CREATE_TABLE_SQL = """
CREATE TABLE IF NOT EXISTS questions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    level ENUM('A1', 'A2', 'B1', 'B2', 'C1') NOT NULL,
    topic ENUM('GRAMMAR', 'VOCABULARY') NOT NULL,
    question VARCHAR(255) NOT NULL UNIQUE,
    choice_1 VARCHAR(100) NOT NULL,
    choice_2 VARCHAR(100) NOT NULL,
    choice_3 VARCHAR(100) NOT NULL,
    choice_4 VARCHAR(100) NOT NULL,
    answer TINYINT NOT NULL CHECK (answer BETWEEN 1 AND 4)
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
"""

INSERT_SQL = """
INSERT IGNORE INTO questions (level, topic, question, choice_1, choice_2, choice_3, choice_4, answer)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
"""


def _load_seed_rows(path: Path) -> list[dict]:
    """Đọc danh sách câu hỏi hợp lệ từ file JSON mẫu; dòng sai thì in cảnh báo và bỏ qua."""
    if not path.is_file():
        print(f"Cảnh báo: không tìm thấy {path}, bỏ qua bước nạp dữ liệu mẫu.", file=sys.stderr)
        return []
    try:
        with open(path, encoding="utf-8-sig") as file:
            raw_list = json.load(file)
    except (OSError, ValueError) as err:
        print(f"Cảnh báo: không đọc được {path.name} ({err}), bỏ qua bước nạp dữ liệu mẫu.", file=sys.stderr)
        return []
    if not isinstance(raw_list, list):
        print(f"Cảnh báo: {path.name} phải là một mảng JSON [...].", file=sys.stderr)
        return []

    valid_rows: list[dict] = []
    for index, item in enumerate(raw_list, start=1):
        if not isinstance(item, dict):
            print(f"Cảnh báo: dòng #{index} trong {path.name} không phải JSON object, bỏ qua.", file=sys.stderr)
            continue
        cleaned, errors = validate_question(item)
        if errors:
            print(f"Cảnh báo: câu #{index} bị bỏ qua ({'; '.join(errors)}).", file=sys.stderr)
            continue
        valid_rows.append(cleaned)
    return valid_rows


def setup_database(seed_path: Path = SEED_FILE) -> None:
    """Tạo database, tạo bảng `questions` và nạp dữ liệu mẫu nếu bảng đang trống."""
    config = load_db_config()
    conn = connect(use_database=False, config=config)
    try:
        cursor = conn.cursor()
        try:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{config.database}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
            cursor.execute(f"USE `{config.database}`")
            cursor.execute(CREATE_TABLE_SQL)
            print(f"Đã sẵn sàng database `{config.database}` và bảng `questions`.")

            cursor.execute("SELECT COUNT(*) FROM questions")
            (existing_count,) = cursor.fetchone()
            if existing_count > 0:
                print(f"Bảng `questions` đã có {existing_count} câu hỏi -> bỏ qua bước nạp dữ liệu mẫu.")
                return

            rows = _load_seed_rows(seed_path)
            if not rows:
                print("Không có câu hỏi mẫu hợp lệ để nạp.")
                return

            params = [
                (
                    row["level"],
                    row["topic"],
                    row["question"],
                    row["choices"][0],
                    row["choices"][1],
                    row["choices"][2],
                    row["choices"][3],
                    row["answer"],
                )
                for row in rows
            ]
            cursor.executemany(INSERT_SQL, params)
            conn.commit()
            print(f"Đã nạp {cursor.rowcount} câu hỏi mẫu từ {seed_path.relative_to(ROOT_DIR)}.")
        finally:
            cursor.close()
    finally:
        conn.close()


def main() -> None:
    try:
        setup_database()
    except Exception as err:
        print(f"Lỗi khởi tạo database: {err}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
