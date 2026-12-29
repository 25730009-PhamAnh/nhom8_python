"""Truy vấn và lưu câu hỏi trong MySQL."""

from typing import Any

import mysql.connector

from quiz_manager.db import connect
from quiz_manager.validator import CleanQuestion

_ERR_DUPLICATE_ENTRY = 1062


class DuplicateQuestionError(Exception):
    """Câu hỏi trùng với một câu đã có trong database."""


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
