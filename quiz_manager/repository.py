"""Truy vấn và lưu câu hỏi trong MySQL."""

from typing import Any

import mysql.connector

from quiz_manager.db import connect
from quiz_manager.validator import CleanQuestion

_ERR_DUPLICATE_ENTRY = 1062


class DuplicateQuestionError(Exception):
    """Câu hỏi trùng với một câu đã có trong database."""


def list_questions(
    keyword: str = "",
    level: str = "",
    topic: str = "",
) -> tuple[list[dict[str, Any]], int]:
    """Trả về câu hỏi khớp bộ lọc cùng tổng số kết quả."""
    conditions: list[str] = []
    params: list[str] = []
    if level:
        conditions.append("level = %s")
        params.append(level)
    if topic:
        conditions.append("topic = %s")
        params.append(topic)
    if keyword:
        conditions.append("LOCATE(LOWER(%s), LOWER(question)) > 0")
        params.append(keyword)

    where_clause = f" WHERE {' AND '.join(conditions)}" if conditions else ""
    connection = connect()
    try:
        cursor = connection.cursor(dictionary=True)
        try:
            cursor.execute(
                f"""
                SELECT id, level, topic, question,
                       CASE answer
                           WHEN 1 THEN choice_1
                           WHEN 2 THEN choice_2
                           WHEN 3 THEN choice_3
                           WHEN 4 THEN choice_4
                       END AS answer_text
                FROM questions
                {where_clause}
                ORDER BY id
                """,
                params,
            )
            questions = list(cursor.fetchall())
            cursor.execute(f"SELECT COUNT(*) AS total FROM questions{where_clause}", params)
            count_row = cursor.fetchone()
            return questions, int(count_row["total"])
        finally:
            cursor.close()
    finally:
        connection.close()


def create_question(question: CleanQuestion) -> int:
    """Lưu câu hỏi đã kiểm tra và trả về ID vừa tạo."""
    sql = (
        "INSERT INTO questions "
        "(level, topic, question, choice_1, choice_2, choice_3, choice_4, answer) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)"
    )
    params = (
        question["level"],
        question["topic"],
        question["question"],
        *question["choices"],
        question["answer"],
    )
    connection = connect()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(sql, params)
            connection.commit()
            return int(cursor.lastrowid)
        except mysql.connector.IntegrityError as error:
            connection.rollback()
            if getattr(error, "errno", None) == _ERR_DUPLICATE_ENTRY:
                raise DuplicateQuestionError("Câu hỏi này đã tồn tại trong database.") from error
            raise
        finally:
            cursor.close()
    finally:
        connection.close()


def get_question(question_id: int) -> dict[str, Any] | None:
    """Lấy câu hỏi có sẵn để hiển thị trong form sửa."""
    connection = connect()
    try:
        cursor = connection.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT id, level, topic, question, choice_1, choice_2, "
                "choice_3, choice_4, answer FROM questions WHERE id = %s",
                (question_id,),
            )
            return cursor.fetchone()
        finally:
            cursor.close()
    finally:
        connection.close()


def update_question(question_id: int, question: CleanQuestion) -> bool:
    """Cập nhật câu hỏi; trả False nếu câu đã bị xoá."""
    sql = (
        "UPDATE questions SET level = %s, topic = %s, question = %s, "
        "choice_1 = %s, choice_2 = %s, choice_3 = %s, choice_4 = %s, answer = %s "
        "WHERE id = %s"
    )
    params = (
        question["level"],
        question["topic"],
        question["question"],
        *question["choices"],
        question["answer"],
        question_id,
    )
    connection = connect()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute(sql, params)
            if cursor.rowcount > 0:
                connection.commit()
                return True

            cursor.execute("SELECT id FROM questions WHERE id = %s", (question_id,))
            question_still_exists = cursor.fetchone() is not None
            connection.commit()
            return question_still_exists
        except mysql.connector.IntegrityError as error:
            connection.rollback()
            if getattr(error, "errno", None) == _ERR_DUPLICATE_ENTRY:
                raise DuplicateQuestionError("Câu hỏi này đã tồn tại trong database.") from error
            raise
        finally:
            cursor.close()
    finally:
        connection.close()


def delete_question(question_id: int) -> bool:
    """Xoá câu hỏi theo ID; trả False nếu câu đã bị xoá."""
    connection = connect()
    try:
        cursor = connection.cursor()
        try:
            cursor.execute("DELETE FROM questions WHERE id = %s", (question_id,))
            connection.commit()
            return cursor.rowcount > 0
        finally:
            cursor.close()
    finally:
        connection.close()
