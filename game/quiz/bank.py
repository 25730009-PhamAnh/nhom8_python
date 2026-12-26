"""Ngân hàng câu hỏi tiếng Anh (Quiz 1): một câu hỏi và cách kiểm tra câu hỏi hợp lệ.

File này là Python thuần, không dùng pygame và không gọi module khác của game.
"""

from dataclasses import dataclass

LEVELS = ("A1", "A2", "B1", "B2", "C1")  # từ thấp đến cao
NUM_CHOICES = 4


@dataclass(frozen=True)
class Question:
    """Một câu hỏi: nội dung, 4 lựa chọn, đáp án đúng (vị trí trong `choices`, đếm từ 0), chủ đề, cấp độ."""

    level: str
    topic: str
    text: str
    choices: tuple[str, ...]
    answer: int

    def is_correct(self, choice_index: int) -> bool:
        """True nếu người chơi chọn đúng. `choice_index` đếm từ 0: phím 1-4 thì truyền phím - 1."""
        return choice_index == self.answer


def _problem(row: object) -> str | None:
    """Trả lý do một câu hỏi bị sai, hoặc None nếu câu đó dùng được."""
    if not isinstance(row, dict):
        return "must be an object {...}"
    for key in ("level", "topic", "question"):
        value = row.get(key)
        if not isinstance(value, str) or not value.strip():
            return f'"{key}" must be a non-empty string'
    if row["level"].strip().upper() not in LEVELS:
        return f'"level" must be one of {", ".join(LEVELS)}'
    choices = row.get("choices")
    if not isinstance(choices, list) or len(choices) != NUM_CHOICES:
        return f'"choices" must be a list of {NUM_CHOICES} strings'
    if any(not isinstance(c, str) or not c.strip() for c in choices):
        return '"choices" must contain only non-empty strings'
    if len({c.strip() for c in choices}) != NUM_CHOICES:
        return '"choices" must not contain duplicates'
    answer = row.get("answer")
    # bool là con của int trong Python nên phải loại riêng (true không phải vị trí 1)
    if isinstance(answer, bool) or not isinstance(answer, int) or not 1 <= answer <= NUM_CHOICES:
        return f'"answer" must be an integer from 1 to {NUM_CHOICES}'
    return None
