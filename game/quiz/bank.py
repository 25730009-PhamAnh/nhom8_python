"""Ngân hàng câu hỏi tiếng Anh, đọc từ data/quiz/questions.json.

Một câu trong file (`answer` là số thứ tự 1-4 của đáp án đúng):
    {"level": "A1", "topic": "GRAMMAR", "question": "...", "choices": ["...", "...", "...", "..."], "answer": 1}
"""

import json
import random
import sys
from dataclasses import dataclass
from pathlib import Path

QUESTIONS_FILE = Path(__file__).resolve().parents[2] / "data" / "quiz" / "questions.json"

LEVELS = ("A1", "A2", "B1", "B2", "C1")  # từ thấp đến cao
CHOICE_COUNT = 4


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


def _is_valid(question: Question) -> bool:
    texts = (question.topic, question.text, *question.choices)
    return (
        question.level in LEVELS
        and len(question.choices) == CHOICE_COUNT
        and all(isinstance(text, str) for text in texts)
        and isinstance(question.answer, int)
        and 0 <= question.answer < CHOICE_COUNT
    )


def _to_question(row: dict) -> Question | None:
    """Đổi một câu trong file JSON thành Question; sai định dạng thì trả None."""
    try:
        question = Question(
            level=row["level"],
            topic=row["topic"],
            text=row["question"],
            choices=tuple(row["choices"]),
            answer=row["answer"] - 1,  # file ghi 1-4, bên trong dùng 0-3
        )
    except (KeyError, TypeError):  # thiếu mục hoặc sai kiểu dữ liệu
        return None
    return question if _is_valid(question) else None


def _load_questions(path: Path | str) -> list[Question]:
    """Đọc các câu hợp lệ. Không đọc được file thì in cảnh báo và trả danh sách rỗng."""
    try:
        # utf-8-sig đọc được cả file có BOM (hay gặp trên Windows)
        rows = json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as error:  # ValueError gồm cả lỗi JSON và lỗi mã hoá chữ
        print(f"Warning: cannot read quiz file ({error})", file=sys.stderr)
        return []
    if not isinstance(rows, list):
        return []
    converted_rows = [_to_question(row) for row in rows]
    return [question for question in converted_rows if question is not None]


class QuizBank:
    """Giữ các câu hỏi và nhớ câu nào đã hỏi trong lượt."""

    def __init__(self, path: Path | str = QUESTIONS_FILE, random_generator: random.Random | None = None) -> None:
        """File thiếu hoặc hỏng thì ngân hàng rỗng. Test truyền `random_generator` có seed."""
        self._questions = _load_questions(path)
        self._asked_questions: set[Question] = set()
        self._random_generator = random_generator or random.Random()

    @property
    def is_empty(self) -> bool:
        """True khi không có câu hỏi hợp lệ nào."""
        return not self._questions

    def __len__(self) -> int:
        """Tổng số câu hỏi hợp lệ."""
        return len(self._questions)

    def get_question(self, level: str) -> Question | None:
        """Lấy ngẫu nhiên một câu chưa hỏi ở cấp `level`. Chỉ trả None khi ngân hàng rỗng.

        Cấp đó hết câu thì lấy ở cấp thấp hơn gần nhất, hết sạch thì cho lặp lại.
        File không có câu nào ở cấp `level` trở xuống thì lấy ở cấp cao hơn gần nhất.
        """
        if level not in LEVELS:
            raise ValueError(f"unknown level: {level!r}")
        if self.is_empty:
            return None
        # Tên cấp độ theo bảng chữ cái cũng là từ thấp đến cao nên so sánh trực tiếp được
        lowest_level = min(question.level for question in self._questions)
        highest_allowed_level = max(level, lowest_level)
        allowed_questions = [question for question in self._questions if question.level <= highest_allowed_level]
        unasked_questions = [question for question in allowed_questions if question not in self._asked_questions]
        if not unasked_questions:  # hết sạch: cho lặp lại
            self._asked_questions.difference_update(allowed_questions)
            unasked_questions = allowed_questions

        nearest_level = max(question.level for question in unasked_questions)
        nearest_questions = [question for question in unasked_questions if question.level == nearest_level]
        chosen_question = self._random_generator.choice(nearest_questions)
        self._asked_questions.add(chosen_question)
        return chosen_question

    def new_round(self) -> None:
        """Bắt đầu lượt mới: các câu đã hỏi được hỏi lại."""
        self._asked_questions.clear()
