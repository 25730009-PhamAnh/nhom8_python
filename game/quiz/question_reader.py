"""Đọc câu hỏi trong MySQL thành câu hỏi của game. Bảng và cách kết nối nằm trong module database/."""

import sys

from sqlalchemy import Engine, NullPool, create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from database.connection import load_connection_url
from database.models import Question as QuestionRow  # một dòng trong bảng, khác với Question của game
from game.quiz.question import LEVELS, Question

TIMEOUT_SECONDS = 3


def _warn(message: str) -> None:
    print(f"Warning: {message}", file=sys.stderr)


def _open_mysql() -> Engine:
    """Chuẩn bị kết nối, chờ tối đa vài giây để MySQL bị treo không làm game đứng. File kết nối sai thì ném lỗi."""
    timeouts = {"connection_timeout": TIMEOUT_SECONDS, "read_timeout": TIMEOUT_SECONDS}
    # NullPool: đọc xong là đóng kết nối, nên MySQL có khởi động lại giữa hai lượt chơi cũng không sao
    return create_engine(load_connection_url(), poolclass=NullPool, connect_args=timeouts)


def _to_question(row: QuestionRow) -> Question:
    return Question(
        level=row.level,
        topic=row.topic,
        text=row.question_text,
        choices=row.options,
        answer=row.correct_index - 1,  # bảng ghi 1-4, trong game dùng 0-3
    )


def _warn_cannot_read(error: Exception) -> None:
    """In lý do trên một dòng, rồi chỉ những chỗ cần kiểm tra."""
    cause = getattr(error, "orig", None) or error  # `orig` là lỗi gốc của MySQL, ngắn hơn lỗi của SQLAlchemy
    reason = " ".join(str(cause).split())
    _warn(f"cannot read questions from MySQL ({type(cause).__name__}: {reason})")
    print(
        "Check that MySQL is running, database/connection.json is correct and database/schema.sql has been run",
        file=sys.stderr,
    )


def read_questions(engine: Engine | None = None) -> list[Question] | None:
    """Đọc mọi câu hỏi. Không đọc được thì in cảnh báo rồi trả None, không ném lỗi.

    Quiz Manager cho thêm cấp độ mới, còn game chỉ có `LEVELS`, nên câu ở cấp khác bị bỏ qua.
    Test truyền `engine` riêng; không truyền thì kết nối theo database/connection.json.
    """
    try:
        with Session(engine or _open_mysql()) as session:
            rows = session.query(QuestionRow).all()
    except (OSError, ValueError, KeyError, TypeError, SQLAlchemyError) as error:
        _warn_cannot_read(error)
        return None
    if not rows:
        _warn("the questions table is empty, run database/schema.sql or add questions in Quiz Manager")
    unknown_levels = [row.level for row in rows if row.level not in LEVELS]
    if unknown_levels:
        level_names = ", ".join(sorted(set(unknown_levels)))
        _warn(f"skipped {len(unknown_levels)} question(s) with a level the game does not have: {level_names}")
    return [_to_question(row) for row in rows if row.level in LEVELS]
