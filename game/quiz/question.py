"""Một câu hỏi tiếng Anh."""

from dataclasses import dataclass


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
