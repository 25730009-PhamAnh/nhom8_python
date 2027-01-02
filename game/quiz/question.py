"""Một câu hỏi tiếng Anh và các cấp độ của game."""

from dataclasses import dataclass

LEVELS = ("A1", "A2", "B1", "B2", "C1")  # từ thấp đến cao


@dataclass(frozen=True)
class Question:
    """Một câu hỏi. `answer` là vị trí đáp án đúng trong `choices`, đếm từ 0."""

    level: str
    topic: str
    text: str
    choices: tuple[str, ...]
    answer: int

    def is_correct(self, choice_index: int) -> bool:
        """True nếu chọn đúng. `choice_index` đếm từ 0."""
        return choice_index == self.answer
