"""Truy vấn danh sách câu hỏi từ MySQL."""

from typing import Any

from quiz_manager.db import connect


def list_questions() -> tuple[list[dict[str, Any]], int]:
    """Trả về câu hỏi cùng nội dung đáp án đúng và tổng số câu."""
    connection = connect()
    try:
        cursor = connection.cursor(dictionary=True)
        try:
            cursor.execute(
                """
                SELECT id, level, topic, question,
                       CASE answer
                           WHEN 1 THEN choice_1
                           WHEN 2 THEN choice_2
                           WHEN 3 THEN choice_3
                           WHEN 4 THEN choice_4
                       END AS answer_text
                FROM questions
                ORDER BY id
                """
            )
            questions = list(cursor.fetchall())
            cursor.execute("SELECT COUNT(*) AS total FROM questions")
            count_row = cursor.fetchone()
            return questions, int(count_row["total"])
        finally:
            cursor.close()
    finally:
        connection.close()
