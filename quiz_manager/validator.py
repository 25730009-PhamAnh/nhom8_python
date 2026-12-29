"""Kiểm tra câu hỏi mới bằng Python thuần."""

from collections import Counter
from collections.abc import Mapping
from typing import TypedDict

LEVELS = ("A1", "A2", "B1", "B2", "C1")
TOPICS = ("GRAMMAR", "VOCABULARY")
MAX_QUESTION_LEN = 200
MAX_CHOICE_LEN = 45


class CleanQuestion(TypedDict):
    level: str
    topic: str
    question: str
    choices: tuple[str, str, str, str]
    answer: int


FieldErrors = dict[str, list[str]]


def _add_error(errors: FieldErrors, field: str, message: str) -> None:
    errors.setdefault(field, []).append(message)


def validate_question(raw: Mapping[str, object]) -> tuple[CleanQuestion | None, FieldErrors]:
    """Chuẩn hoá các trường và trả lỗi gắn với từng ô nhập."""
    errors: FieldErrors = {}
    level_value = raw.get("level")
    topic_value = raw.get("topic")
    question_value = raw.get("question")

    level = level_value.strip().upper() if isinstance(level_value, str) else ""
    topic = topic_value.strip().upper() if isinstance(topic_value, str) else ""
    question = question_value.strip() if isinstance(question_value, str) else ""

    if level not in LEVELS:
        _add_error(errors, "level", f"Cấp độ phải là một trong {', '.join(LEVELS)}.")
    if topic not in TOPICS:
        _add_error(errors, "topic", f"Loại câu hỏi phải là {', '.join(TOPICS)}.")
    if not question:
        _add_error(errors, "question", "Nội dung câu hỏi không được để trống.")
    elif len(question) > MAX_QUESTION_LEN:
        _add_error(errors, "question", f"Câu hỏi tối đa {MAX_QUESTION_LEN} ký tự.")

    choices = [
        value.strip() if isinstance(value, str) else ""
        for value in (raw.get(f"choice_{index}") for index in range(1, 5))
    ]
    folded_counts = Counter(choice.casefold() for choice in choices if choice)
    for index, choice in enumerate(choices, start=1):
        field = f"choice_{index}"
        if not choice:
            _add_error(errors, field, f"Đáp án {index} không được để trống.")
        elif len(choice) > MAX_CHOICE_LEN:
            _add_error(errors, field, f"Đáp án tối đa {MAX_CHOICE_LEN} ký tự.")
        if choice and folded_counts[choice.casefold()] > 1:
            _add_error(errors, field, "4 đáp án phải khác nhau.")

    answer_value = raw.get("answer")
    if isinstance(answer_value, int) and not isinstance(answer_value, bool):
        answer = answer_value
    elif isinstance(answer_value, str) and answer_value in {"1", "2", "3", "4"}:
        answer = int(answer_value)
    else:
        answer = 0
    if not 1 <= answer <= 4:
        _add_error(errors, "answer", "Hãy chọn đáp án đúng từ 1 đến 4.")

    if errors:
        return None, errors

    return (
        {
            "level": level,
            "topic": topic,
            "question": question,
            "choices": (choices[0], choices[1], choices[2], choices[3]),
            "answer": answer,
        },
        {},
    )
