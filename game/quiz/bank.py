"""Ngân hàng câu hỏi tiếng Anh: đọc file JSON, kiểm tra, rồi phát câu hỏi theo cấp độ.

File này là Python thuần, không dùng pygame và không gọi module khác của game.

Cách dùng:
    bank = QuizBank()
    question = bank.get_question("B1")   # Question hoặc None
    if question is None:
        ...                              # hết câu hoặc file hỏng (xem bank.is_empty)
    question.is_correct(2)               # người chơi chọn lựa chọn thứ 3 (đếm từ 0)
    bank.new_round()                     # bắt đầu lượt chơi mới: được hỏi lại mọi câu

Định dạng data/quiz/questions.json: một list, mỗi phần tử là một câu hỏi:
    {"level": "A1", "topic": "grammar", "question": "...",
     "choices": ["...", "...", "...", "..."], "answer": 0}
`answer` là vị trí (đếm từ 0) của đáp án đúng trong `choices`.
"""

import json
import random
import sys
from dataclasses import dataclass
from pathlib import Path

# Tính từ vị trí file này nên chạy game từ thư mục nào cũng tìm được dữ liệu
QUIZ_DIR = Path(__file__).resolve().parents[2] / "data" / "quiz"
QUESTIONS_FILE = "questions.json"

LEVELS = ("A1", "A2", "B1", "B2", "C1")  # từ thấp đến cao
NUM_CHOICES = 4


@dataclass(frozen=True)
class Question:
    """Một câu hỏi: nội dung, 4 lựa chọn, vị trí đáp án đúng (đếm từ 0), chủ đề và cấp độ."""

    level: str
    topic: str
    text: str
    choices: tuple[str, ...]
    answer: int

    def is_correct(self, choice_index: int) -> bool:
        """True nếu người chơi chọn đúng đáp án."""
        return choice_index == self.answer


def _warn(message: str) -> None:
    """In cảnh báo ra stderr (giống assets.py) để người soạn câu hỏi biết chỗ nào sai."""
    print(f"Warning: {message}", file=sys.stderr)


def _read_list(path: Path) -> list | None:
    """Đọc một file JSON có gốc là list; không đọc được thì in cảnh báo rồi trả None."""
    try:
        # utf-8-sig đọc được cả file có BOM (một số trình soạn thảo trên Windows lưu kèm BOM)
        with open(path, encoding="utf-8-sig") as file:
            data = json.load(file)
    except (OSError, ValueError) as err:  # ValueError gồm cả JSONDecodeError, UnicodeDecodeError
        _warn(f"{path.name}: cannot read ({err})")
        return None
    if not isinstance(data, list):
        _warn(f"{path.name}: must be a JSON list [...]")
        return None
    return data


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
    if isinstance(answer, bool) or not isinstance(answer, int) or not 0 <= answer < NUM_CHOICES:
        return f'"answer" must be an integer from 0 to {NUM_CHOICES - 1}'
    return None


class QuizBank:
    """Giữ các câu hỏi hợp lệ và nhớ câu nào đã hỏi trong lượt chơi hiện tại."""

    def __init__(self, path: Path | str | None = None, rng: random.Random | None = None) -> None:
        """`path` mặc định là data/quiz/questions.json; `rng` truyền vào để test cho chắc kết quả."""
        self._path = Path(path) if path is not None else QUIZ_DIR / QUESTIONS_FILE
        self._rng = rng if rng is not None else random.Random()
        self._by_level: dict[str, list[Question]] = {level: [] for level in LEVELS}
        self._asked: set[Question] = set()  # các câu đã hỏi trong lượt này
        self._load()

    def _load(self) -> None:
        """Đọc file; câu sai bị bỏ qua (có cảnh báo), các câu đúng vẫn dùng được."""
        rows = _read_list(self._path)
        if rows is None:
            return
        seen: set[str] = set()
        for number, row in enumerate(rows, start=1):
            problem = _problem(row)
            if problem is not None:
                _warn(f"{self._path.name} item {number}: {problem}, skipped")
                continue
            question = Question(
                level=row["level"].strip().upper(),
                topic=row["topic"].strip(),
                text=row["question"].strip(),
                choices=tuple(c.strip() for c in row["choices"]),
                answer=row["answer"],
            )
            if question.text in seen:  # trùng nội dung thì người chơi sẽ thấy "lặp câu"
                _warn(f"{self._path.name} item {number}: duplicate question, skipped")
                continue
            seen.add(question.text)
            self._by_level[question.level].append(question)
        if self.is_empty:
            _warn(f"{self._path.name}: no valid question")

    @property
    def is_empty(self) -> bool:
        """True khi không có câu hỏi hợp lệ nào (file thiếu, hỏng hoặc trống)."""
        return not any(self._by_level.values())

    def __len__(self) -> int:
        """Tổng số câu hỏi hợp lệ, không phụ thuộc đã hỏi hay chưa."""
        return sum(len(questions) for questions in self._by_level.values())

    def get_question(self, level: str) -> Question | None:
        """Lấy ngẫu nhiên một câu chưa hỏi trong lượt này ở cấp `level`.

        Cấp đó hết câu thì lấy ở cấp thấp hơn kế bên (B2 -> B1 -> A2 -> A1).
        Trả None khi không còn câu nào chưa hỏi từ cấp đó trở xuống, hoặc ngân hàng rỗng
        (phân biệt bằng `is_empty`). `level` sai là lỗi của người gọi nên báo ValueError.
        """
        if level not in LEVELS:
            raise ValueError(f"level must be one of {', '.join(LEVELS)}, got {level!r}")
        for current in reversed(LEVELS[: LEVELS.index(level) + 1]):
            pool = [q for q in self._by_level[current] if q not in self._asked]
            if pool:
                question = self._rng.choice(pool)
                self._asked.add(question)
                return question
        return None

    def new_round(self) -> None:
        """Bắt đầu lượt chơi mới: xoá danh sách câu đã hỏi."""
        self._asked.clear()
