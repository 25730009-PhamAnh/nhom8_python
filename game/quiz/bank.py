"""Ngân hàng câu hỏi tiếng Anh (Quiz 1): cấu trúc của một câu hỏi.

File này là Python thuần, không dùng pygame và không gọi module khác của game.
"""

from dataclasses import dataclass

LEVELS = ("A1", "A2", "B1", "B2", "C1")  # từ thấp đến cao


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
