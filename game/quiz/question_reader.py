"""Lấy câu hỏi và danh sách cấp từ Quiz Manager qua API. Game không kết nối MySQL, chỉ Quiz Manager làm việc đó."""

import json
import sys
from collections.abc import Callable
from http.client import HTTPException
from urllib.error import HTTPError
from urllib.request import ProxyHandler, build_opener

from game.quiz.question import Question

QUESTIONS_PATH = "/api/questions"
LEVELS_PATH = "/api/levels"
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


def _read_items(server_url: str, path: str, convert: Callable[[dict], object], name: str) -> list | None:
    """Lấy danh sách ở `path` rồi đổi từng mục bằng `convert`. `name` là tên thứ đang lấy, để in cảnh báo.

    Không lấy được thì in cảnh báo rồi trả None, không ném lỗi.
    """
    try:
        with _opener.open(server_url.rstrip("/") + path, timeout=TIMEOUT_SECONDS) as response:
            return [convert(item) for item in json.load(response)["items"]]
    except (OSError, ValueError, KeyError, TypeError, HTTPException) as error:
        _warn(f"cannot read {name} from Quiz Manager ({_reason(error)})")
        if not isinstance(error, HTTPError):  # HTTPError nghĩa là server đang chạy nhưng báo lỗi
            print(f"Check that Quiz Manager is running at {server_url} (python -m quiz_manager)", file=sys.stderr)
        return None


def read_questions(server_url: str) -> list[Question] | None:
    """Lấy mọi câu hỏi; không lấy được thì trả None."""
    questions = _read_items(server_url, QUESTIONS_PATH, _to_question, "questions")
    if questions == []:
        _warn("Quiz Manager has no questions, add some there or run quiz_manager/database/schema.sql")
    return questions


def read_levels(server_url: str) -> list[str] | None:
    """Lấy tên mọi cấp, kể cả cấp chưa có câu hỏi; không lấy được thì trả None."""
    return _read_items(server_url, LEVELS_PATH, lambda item: item["name"], "levels")
