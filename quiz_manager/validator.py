"""Kiểm tra tính hợp lệ của câu hỏi trước khi lưu vào MySQL.

Dùng chung cho cả `setup_database.py` (khi nạp dữ liệu mồi từ JSON) và trang web Flask (khi thêm/sửa câu hỏi).
"""

from typing import Any

LEVELS = ("A1", "A2", "B1", "B2", "C1")
TOPICS = ("GRAMMAR", "VOCABULARY")
MAX_QUESTION_LEN = 200
MAX_CHOICE_LEN = 45


def _clean_text(value: Any) -> str:
    """Chuyển sang chuỗi và bỏ khoảng trắng thừa hai đầu; không phải chuỗi thì trả chuỗi rỗng."""
    return value.strip() if isinstance(value, str) else ""


def validate_question(raw: dict[str, Any]) -> tuple[dict[str, Any] | None, list[str]]:
    """Kiểm tra và chuẩn hoá một câu hỏi.

    Đầu vào `raw` có thể chứa:
    - `level`, `topic`, `question`, `answer`
    - `choices`: list/tuple 4 chuỗi (từ JSON), HOẶC 4 khoá riêng `choice_1`..`choice_4` (từ form web).

    Trả về `(cleaned, errors)`:
    - Hợp lệ: `(dict đã chuẩn hoá gồm level, topic, question, choices, answer, [])`
    - Có lỗi: `(None, [danh sách thông báo lỗi tiếng Việt])`
    """
    errors: list[str] = []

    level = _clean_text(raw.get("level")).upper()
    if level not in LEVELS:
        errors.append(f"Cấp độ phải là một trong {', '.join(LEVELS)}.")

    topic = _clean_text(raw.get("topic")).upper()
    if topic not in TOPICS:
        errors.append(f"Loại câu hỏi phải là một trong {', '.join(TOPICS)}.")

    question = _clean_text(raw.get("question"))
    if not question:
        errors.append("Nội dung câu hỏi không được để trống.")
    elif len(question) > MAX_QUESTION_LEN:
        errors.append(f"Nội dung câu hỏi tối đa {MAX_QUESTION_LEN} ký tự (hiện có {len(question)}).")

    if "choices" in raw and isinstance(raw["choices"], (list, tuple)):
        raw_choices = list(raw["choices"])
    else:
        raw_choices = [raw.get(f"choice_{i}") for i in range(1, 5)]

    if len(raw_choices) != 4:
        errors.append("Phải có đúng 4 đáp án.")
        choices: list[str] = []
    else:
        choices = [_clean_text(c) for c in raw_choices]
        for idx, choice in enumerate(choices, start=1):
            if not choice:
                errors.append(f"Đáp án {idx} không được để trống.")
            elif len(choice) > MAX_CHOICE_LEN:
                errors.append(f"Đáp án {idx} tối đa {MAX_CHOICE_LEN} ký tự (hiện có {len(choice)}).")
        non_empty = [c.casefold() for c in choices if c]
        if len(non_empty) == 4 and len(set(non_empty)) < 4:
            errors.append("4 đáp án phải khác nhau, không được trùng lặp.")

    raw_answer = raw.get("answer")
    answer: int | None = None
    if isinstance(raw_answer, bool):
        errors.append("Đáp án đúng phải là số từ 1 đến 4.")
    else:
        try:
            parsed = int(raw_answer)
            if 1 <= parsed <= 4:
                answer = parsed
            else:
                errors.append("Đáp án đúng phải nằm trong khoảng từ 1 đến 4.")
        except (TypeError, ValueError):
            errors.append("Đáp án đúng phải là số nguyên từ 1 đến 4.")

    if errors:
        return None, errors

    return (
        {
            "level": level,
            "topic": topic,
            "question": question,
            "choices": tuple(choices),
            "answer": answer,
        },
        [],
    )
