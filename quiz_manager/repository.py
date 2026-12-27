"""Các thao tác CRUD trên bảng `questions` trong MySQL (dùng parameterized query chống SQL Injection)."""

from typing import Any

import mysql.connector

from quiz_manager.db import connect
from quiz_manager.validator import LEVELS

_ERR_DUPLICATE_ENTRY = 1062


class DuplicateQuestionError(Exception):
    """Ném ra khi nội dung câu hỏi bị trùng với một câu đã có trong bảng `questions`."""


def list_questions(level: str = "", topic: str = "", keyword: str = "") -> list[dict[str, Any]]:
    """Lấy danh sách câu hỏi, hỗ trợ lọc theo cấp độ, loại và từ khoá (mới nhất lên đầu)."""
    conditions: list[str] = []
    params: list[Any] = []

    if level:
        conditions.append("level = %s")
        params.append(level)
    if topic:
        conditions.append("topic = %s")
        params.append(topic)
    if keyword:
        like = f"%{keyword}%"
        conditions.append(
            "(question LIKE %s OR choice_1 LIKE %s OR choice_2 LIKE %s OR choice_3 LIKE %s OR choice_4 LIKE %s)"
        )
        params.extend([like] * 5)

    sql = (
        "SELECT id, level, topic, question, choice_1, choice_2, choice_3, choice_4, answer "
        "FROM questions"
    )
    if conditions:
        sql += " WHERE " + " AND ".join(conditions)
    sql += " ORDER BY id DESC"

    conn = connect()
    try:
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(sql, params)
            return list(cursor.fetchall())
        finally:
            cursor.close()
    finally:
        conn.close()


def count_by_level() -> dict[str, int]:
    """Đếm số câu hỏi hiện có theo từng cấp độ A1..C1."""
    counts = {lvl: 0 for lvl in LEVELS}
    conn = connect()
    try:
        cursor = conn.cursor()
        try:
            cursor.execute("SELECT level, COUNT(*) FROM questions GROUP BY level")
            for level, total in cursor.fetchall():
                if level in counts:
                    counts[level] = int(total)
            return counts
        finally:
            cursor.close()
    finally:
        conn.close()


def get_question(qid: int) -> dict[str, Any] | None:
    """Lấy một câu hỏi theo `id`; không tồn tại thì trả None."""
    conn = connect()
    try:
        cursor = conn.cursor(dictionary=True)
        try:
            cursor.execute(
                "SELECT id, level, topic, question, choice_1, choice_2, choice_3, choice_4, answer "
                "FROM questions WHERE id = %s",
                (qid,),
            )
            return cursor.fetchone()
        finally:
            cursor.close()
    finally:
        conn.close()


def create_question(cleaned: dict[str, Any]) -> int:
    """Thêm câu hỏi mới (đã qua `validate_question`). Trả về `id` vừa tạo."""
    sql = (
        "INSERT INTO questions (level, topic, question, choice_1, choice_2, choice_3, choice_4, answer) "
        "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)"
    )
    params = (
        cleaned["level"],
        cleaned["topic"],
        cleaned["question"],
        cleaned["choices"][0],
        cleaned["choices"][1],
        cleaned["choices"][2],
        cleaned["choices"][3],
        cleaned["answer"],
    )
    conn = connect()
    try:
        cursor = conn.cursor()
        try:
            cursor.execute(sql, params)
            conn.commit()
            return int(cursor.lastrowid)
        except mysql.connector.IntegrityError as err:
            conn.rollback()
            if getattr(err, "errno", None) == _ERR_DUPLICATE_ENTRY:
                raise DuplicateQuestionError("Câu hỏi này đã tồn tại trong cơ sở dữ liệu.") from err
            raise
        finally:
            cursor.close()
    finally:
        conn.close()


def update_question(qid: int, cleaned: dict[str, Any]) -> bool:
    """Cập nhật câu hỏi theo `id`. Trả True nếu tìm thấy câu hỏi để cập nhật."""
    sql = (
        "UPDATE questions "
        "SET level = %s, topic = %s, question = %s, "
        "    choice_1 = %s, choice_2 = %s, choice_3 = %s, choice_4 = %s, answer = %s "
        "WHERE id = %s"
    )
    params = (
        cleaned["level"],
        cleaned["topic"],
        cleaned["question"],
        cleaned["choices"][0],
        cleaned["choices"][1],
        cleaned["choices"][2],
        cleaned["choices"][3],
        cleaned["answer"],
        qid,
    )
    conn = connect()
    try:
        cursor = conn.cursor()
        try:
            cursor.execute(sql, params)
            conn.commit()
            return cursor.rowcount > 0
        except mysql.connector.IntegrityError as err:
            conn.rollback()
            if getattr(err, "errno", None) == _ERR_DUPLICATE_ENTRY:
                raise DuplicateQuestionError("Nội dung câu hỏi bị trùng với một câu khác.") from err
            raise
        finally:
            cursor.close()
    finally:
        conn.close()


def delete_question(qid: int) -> bool:
    """Xoá câu hỏi theo `id`. Trả True nếu có bản ghi bị xoá."""
    conn = connect()
    try:
        cursor = conn.cursor()
        try:
            cursor.execute("DELETE FROM questions WHERE id = %s", (qid,))
            conn.commit()
            return cursor.rowcount > 0
        finally:
            cursor.close()
    finally:
        conn.close()
