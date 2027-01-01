"""Kiểm tra dữ liệu câu hỏi bằng Python thuần (không cần Flask hay MySQL)."""

MAX_QUESTION_LEN = 200
MAX_OPTION_LEN = 45


def validate_question_data(
    data: dict,
    valid_levels: list[str],
    valid_topics: list[str],
) -> tuple[dict, dict[str, str]]:
    """Làm sạch dữ liệu và trả về (cleaned_data, errors)."""
    errors: dict[str, str] = {}

    level = str(data.get("level", "")).strip()
    topic = str(data.get("topic", "")).strip()
    question_text = str(data.get("question_text", "")).strip()
    options = [str(data.get(f"option_{i}", "")).strip() for i in range(1, 5)]

    if not level or level not in valid_levels:
        errors["level"] = "Vui lòng chọn cấp độ hợp lệ."

    if not topic or topic not in valid_topics:
        errors["topic"] = "Vui lòng chọn chủ đề hợp lệ."

    if not question_text:
        errors["question_text"] = "Không được để trống câu hỏi."
    elif len(question_text) > MAX_QUESTION_LEN:
        errors["question_text"] = f"Câu hỏi tối đa {MAX_QUESTION_LEN} ký tự."

    for idx, opt in enumerate(options, start=1):
        key = f"option_{idx}"
        if not opt:
            errors[key] = f"Không được để trống đáp án {idx}."
        elif len(opt) > MAX_OPTION_LEN:
            errors[key] = f"Đáp án tối đa {MAX_OPTION_LEN} ký tự."

    non_empty = [opt.lower() for opt in options if opt]
    if len(non_empty) == 4 and len(set(non_empty)) < 4:
        errors["options"] = "4 đáp án phải khác nhau."

    try:
        correct_index = int(data.get("correct_index", 0))
    except (TypeError, ValueError):
        correct_index = 0

    if correct_index not in (1, 2, 3, 4):
        errors["correct_index"] = "Đáp án đúng phải từ 1 đến 4."

    cleaned = {
        "level": level,
        "topic": topic,
        "question_text": question_text,
        "option_1": options[0],
        "option_2": options[1],
        "option_3": options[2],
        "option_4": options[3],
        "correct_index": correct_index,
    }
    return cleaned, errors
