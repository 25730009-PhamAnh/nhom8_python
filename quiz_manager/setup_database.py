"""Tạo database câu hỏi và nạp dữ liệu mẫu nếu bảng còn trống.

Chạy từ thư mục gốc repo: `python -m quiz_manager.setup_database`.
"""

import json
import sys
from pathlib import Path
from typing import Any

import mysql.connector

from quiz_manager.db import ROOT_DIR, connect, load_db_config

SEED_FILE = ROOT_DIR / "data" / "quiz" / "questions.json"
LEVELS = {"A1", "A2", "B1", "B2", "C1"}
TOPICS = {"GRAMMAR", "VOCABULARY"}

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
) CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci
"""

INSERT_SQL = """
INSERT IGNORE INTO questions
    (level, topic, question, choice_1, choice_2, choice_3, choice_4, answer)
VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
"""


def _load_seed_rows(path: Path) -> list[tuple[Any, ...]]:
    """Đọc và kiểm tra mọi câu trước khi gửi chúng vào database."""
    if not path.is_file():
        raise FileNotFoundError(f"Không tìm thấy file câu hỏi mẫu: {path}")

    try:
        rows = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:
        raise ValueError(f"Không đọc được file câu hỏi mẫu {path}: {error}") from error
    if not isinstance(rows, list):
        raise ValueError(f"{path} phải chứa một mảng JSON.")

    seed_rows: list[tuple[Any, ...]] = []
    seen_questions: set[str] = set()
    for index, row in enumerate(rows, start=1):
        if not isinstance(row, dict):
            raise ValueError(f"Câu hỏi #{index} trong {path.name} không phải JSON object.")

        level = row.get("level")
        topic = row.get("topic")
        question = row.get("question")
        choices = row.get("choices")
        answer = row.get("answer")
        if (
            not isinstance(level, str)
            or level not in LEVELS
            or not isinstance(topic, str)
            or topic not in TOPICS
        ):
            raise ValueError(f"Câu hỏi #{index} có cấp độ hoặc loại không hợp lệ.")
        if not isinstance(question, str) or not question.strip() or len(question.strip()) > 200:
            raise ValueError(f"Câu hỏi #{index} phải có nội dung dài từ 1 đến 200 ký tự.")
        if (
            not isinstance(choices, list)
            or len(choices) != 4
            or any(not isinstance(choice, str) or not choice.strip() for choice in choices)
            or any(len(choice.strip()) > 45 for choice in choices)
        ):
            raise ValueError(f"Câu hỏi #{index} phải có 4 đáp án, mỗi đáp án dài từ 1 đến 45 ký tự.")
        if len({choice.strip().casefold() for choice in choices}) != 4:
            raise ValueError(f"Câu hỏi #{index} có các đáp án bị trùng.")
        if isinstance(answer, bool) or not isinstance(answer, int) or not 1 <= answer <= 4:
            raise ValueError(f"Đáp án đúng của câu hỏi #{index} phải là số từ 1 đến 4.")

        question = question.strip()
        if question in seen_questions:
            raise ValueError(f"Nội dung câu hỏi #{index} bị trùng trong {path.name}.")
        seen_questions.add(question)
        seed_rows.append((level, topic, question, *(choice.strip() for choice in choices), answer))

    return seed_rows


def setup_database(seed_path: Path = SEED_FILE) -> int:
    """Tạo database/bảng và nạp mẫu nếu bảng rỗng; trả về số câu hiện có."""
    config = load_db_config()
    connection = connect(use_database=False, config=config)
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(
                f"CREATE DATABASE IF NOT EXISTS `{config.database}` "
                "CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci"
            )
            cursor.execute(f"USE `{config.database}`")
            cursor.execute(CREATE_TABLE_SQL)
            cursor.execute("SELECT COUNT(*) FROM questions")
            (existing_count,) = cursor.fetchone()

            if existing_count == 0:
                seed_rows = _load_seed_rows(seed_path)
                if seed_rows:
                    cursor.executemany(INSERT_SQL, seed_rows)
                    connection.commit()

            cursor.execute("SELECT COUNT(*) FROM questions")
            (question_count,) = cursor.fetchone()
            print(f"Database `{config.database}` có {question_count} câu hỏi.")
            return int(question_count)
        except mysql.connector.Error:
            connection.rollback()
            raise
        finally:
            cursor.close()
    finally:
        connection.close()


def main() -> int:
    """Chạy setup và in hướng khắc phục thay vì traceback cho lỗi cấu hình/MySQL."""
    try:
        setup_database()
    except FileNotFoundError as error:
        print(f"Lỗi: {error}", file=sys.stderr)
        return 1
    except (ValueError, OSError, mysql.connector.Error) as error:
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
