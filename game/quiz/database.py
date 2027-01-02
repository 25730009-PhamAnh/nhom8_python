"""Đọc câu hỏi từ bảng `questions` trong MySQL, cùng bảng mà Quiz Manager quản lý.

Thông tin kết nối ghi trong data/connection.json. Bảng được tạo bằng quiz_manager/schema.sql.
"""

import json
import sys
from pathlib import Path

from sqlalchemy import URL, Engine, NullPool, create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column

from game.quiz.question import LEVELS, Question

CONNECTION_FILE = Path(__file__).resolve().parents[2] / "data" / "connection.json"
DEFAULT_PORT = 3306
TIMEOUT_SECONDS = 3


class Base(DeclarativeBase):
    """Lớp cha mà SQLAlchemy cần để khai báo bảng."""


class QuestionRow(Base):
    """Một dòng của bảng `questions`. Tên cột phải khớp với quiz_manager/schema.sql."""

    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(primary_key=True)
    level: Mapped[str]
    topic: Mapped[str]
    question_text: Mapped[str]
    option_1: Mapped[str]
    option_2: Mapped[str]
    option_3: Mapped[str]
    option_4: Mapped[str]
    correct_index: Mapped[int]  # số thứ tự đáp án đúng, từ 1 đến 4


def _warn(message: str) -> None:
    print(f"Warning: {message}", file=sys.stderr)


def open_database() -> Engine:
    """Chuẩn bị kết nối theo data/connection.json. File thiếu hoặc sai thì ném lỗi."""
    # utf-8-sig đọc được cả file có BOM (hay gặp trên Windows)
    settings = json.loads(CONNECTION_FILE.read_text(encoding="utf-8-sig"))
    url = URL.create(
        "mysql+mysqlconnector",
        username=settings["user"],
        password=str(settings["password"]),
        host=settings["host"],
        port=settings.get("port", DEFAULT_PORT),
        database=settings["database"],
    )
    timeouts = {"connection_timeout": TIMEOUT_SECONDS, "read_timeout": TIMEOUT_SECONDS}
    # NullPool: đọc xong là đóng kết nối, nên MySQL có khởi động lại giữa hai lượt chơi cũng không sao
    return create_engine(url, poolclass=NullPool, connect_args=timeouts)


def _to_question(row: QuestionRow) -> Question:
    return Question(
        level=row.level,
        topic=row.topic,
        text=row.question_text,
        choices=(row.option_1, row.option_2, row.option_3, row.option_4),
        answer=row.correct_index - 1,  # bảng ghi 1-4, trong game dùng 0-3
    )


def _warn_cannot_read(error: Exception) -> None:
    """In lý do trên một dòng, rồi chỉ những chỗ cần kiểm tra."""
    cause = getattr(error, "orig", None) or error  # `orig` là lỗi gốc của MySQL, ngắn hơn lỗi của SQLAlchemy
    reason = " ".join(str(cause).split())
    _warn(f"cannot read questions from MySQL ({type(cause).__name__}: {reason})")
    print(
        "Check that MySQL is running, data/connection.json is correct and quiz_manager/schema.sql has been run",
        file=sys.stderr,
    )


def read_questions(engine: Engine | None = None) -> list[Question] | None:
    """Đọc mọi câu hỏi. Không đọc được thì in cảnh báo rồi trả None, không ném lỗi.

    Quiz Manager cho thêm cấp độ mới, còn game chỉ có `LEVELS`, nên câu ở cấp khác bị bỏ qua.
    Test truyền `engine` riêng; không truyền thì kết nối theo data/connection.json.
    """
    try:
        with Session(engine or open_database()) as session:
            rows = session.query(QuestionRow).all()
    except (OSError, ValueError, KeyError, TypeError, SQLAlchemyError) as error:
        _warn_cannot_read(error)
        return None
    if not rows:
        _warn("the questions table is empty, run quiz_manager/schema.sql or add questions in Quiz Manager")
    unknown_levels = [row.level for row in rows if row.level not in LEVELS]
    if unknown_levels:
        level_names = ", ".join(sorted(set(unknown_levels)))
        _warn(f"skipped {len(unknown_levels)} question(s) with a level the game does not have: {level_names}")
    return [_to_question(row) for row in rows if row.level in LEVELS]
