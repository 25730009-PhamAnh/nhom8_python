"""Lấy câu hỏi từ Quiz Manager qua API. Game không kết nối MySQL, chỉ Quiz Manager làm việc đó."""

import json
import sys
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.request import ProxyHandler, build_opener

from game.quiz.question import LEVELS, Question

QUESTIONS_PATH = "/api/questions"
TIMEOUT_SECONDS = 3  # để server bị treo không làm game đứng

_opener = build_opener(ProxyHandler({}))  # gọi thẳng tới server, không đi qua proxy của máy


def _warn(message: str) -> None:
    print(f"Warning: {message}", file=sys.stderr)


def _to_question(item: dict) -> Question:
    """Đổi một câu trong câu trả lời của API thành Question; thiếu mục thì ném KeyError."""
    return Question(
        level=item["level"],
        topic=item["topic"],
        text=item["question_text"],
        choices=(item["option_1"], item["option_2"], item["option_3"], item["option_4"]),
        answer=item["correct_index"] - 1,  # API ghi 1-4, trong game dùng 0-3
    )


def _reason(error: Exception) -> str:
    """Lý do lỗi. Server có gửi kèm lời giải thích (ví dụ MySQL chưa bật) thì dùng lời đó."""
    if isinstance(error, HTTPError):
        try:
            return f"HTTP {error.code}: {json.load(error)['error']}"
        except (OSError, ValueError, KeyError, TypeError, HTTPException):
            pass  # câu trả lời không phải của Quiz Manager
    return f"{type(error).__name__}: {error}"


def read_questions(server_url: str) -> list[Question] | None:
    """Lấy mọi câu hỏi. Không lấy được thì in cảnh báo rồi trả None, không ném lỗi.

    Quiz Manager cho thêm cấp độ mới, còn game chỉ có `LEVELS`, nên câu ở cấp khác bị bỏ qua.
    """
    try:
        with _opener.open(server_url.rstrip("/") + QUESTIONS_PATH, timeout=TIMEOUT_SECONDS) as response:
            questions = [_to_question(item) for item in json.load(response)["items"]]
    except (OSError, ValueError, KeyError, TypeError, HTTPException) as error:
        _warn(f"cannot read questions from Quiz Manager ({_reason(error)})")
        if not isinstance(error, HTTPError):  # HTTPError nghĩa là server đang chạy nhưng báo lỗi
            print(f"Check that Quiz Manager is running at {server_url} (python -m quiz_manager)", file=sys.stderr)
        return None
    if not questions:
        _warn("Quiz Manager has no questions, add some there or run quiz_manager/database/schema.sql")
    unknown_levels = [question.level for question in questions if question.level not in LEVELS]
    if unknown_levels:
        level_names = ", ".join(sorted(set(unknown_levels)))
        _warn(f"skipped {len(unknown_levels)} question(s) with a level the game does not have: {level_names}")
    return [question for question in questions if question.level in LEVELS]
