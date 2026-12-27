"""Ngân hàng câu hỏi tiếng Anh (Quiz 1-4): cấu trúc câu hỏi, đọc file JSON, lấy câu theo cấp độ, không lặp câu.

File này là Python thuần, không dùng pygame và không gọi module khác của game.
"""

import json
import random
import sys
from dataclasses import dataclass
from pathlib import Path

# Tính từ vị trí file này nên chạy game từ thư mục nào cũng tìm được dữ liệu
QUESTIONS_FILE = Path(__file__).resolve().parents[2] / "data" / "quiz" / "questions.json"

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


def _to_question(row: dict) -> Question | None:
    """Chuyển một câu trong file JSON thành Question; câu sai định dạng thì trả None."""
    try:
        # JSON ghi đáp án 1-4, bên trong dùng chỉ số 0-3
        question = Question(
            row["level"], row["topic"], row["question"], tuple(row["choices"]), row["answer"] - 1
        )
    except (KeyError, TypeError):  # thiếu mục hoặc sai kiểu dữ liệu
        return None
    is_text = all(isinstance(s, str) for s in (question.topic, question.text, *question.choices))
    is_answer = isinstance(question.answer, int) and question.answer in range(4)
    is_valid = question.level in LEVELS and len(question.choices) == 4
    return question if is_text and is_answer and is_valid else None


class QuizBank:
    """Giữ các câu hỏi đọc từ file JSON."""

    def __init__(self, path: Path | str = QUESTIONS_FILE, rng: random.Random | None = None) -> None:
        """Đọc câu hỏi từ `path`. File thiếu hoặc hỏng thì in cảnh báo, ngân hàng rỗng.

        Test truyền `rng` có seed để kết quả ngẫu nhiên luôn giống nhau.
        """
        self._rng = rng or random.Random()
        self._questions: list[Question] = []
        self._asked: set[Question] = set()  # các câu đã hỏi trong lượt chơi này
        try:
            # utf-8-sig đọc được cả file có BOM (một số trình soạn thảo trên Windows lưu kèm BOM)
            rows = json.loads(Path(path).read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as err:  # ValueError gồm cả lỗi JSON và lỗi mã hoá chữ
            print(f"Warning: cannot read quiz file ({err})", file=sys.stderr)
            return
        if isinstance(rows, list):
            self._questions = [q for q in map(_to_question, rows) if q is not None]

    @property
    def is_empty(self) -> bool:
        """True khi không có câu hỏi hợp lệ nào (file thiếu, hỏng hoặc trống)."""
        return not self._questions

    def __len__(self) -> int:
        """Tổng số câu hỏi hợp lệ."""
        return len(self._questions)

    def get_question(self, level: str) -> Question | None:
        """Lấy ngẫu nhiên một câu chưa hỏi ở cấp `level`; None nếu cấp đó hết câu."""
        if level not in LEVELS:
            raise ValueError(f"unknown level: {level!r}")
        questions = [q for q in self._questions if q.level == level and q not in self._asked]
        if not questions:
            return None
        question = self._rng.choice(questions)
        self._asked.add(question)
        return question

    def new_round(self) -> None:
        """Bắt đầu lượt chơi mới: các câu đã hỏi được hỏi lại."""
        self._asked.clear()
