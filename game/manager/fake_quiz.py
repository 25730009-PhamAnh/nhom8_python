"""Quiz GIẢ, chỉ để Manager có câu hỏi gửi cho Core trước khi có Quiz thật.

Ghép Quiz thật thì xoá file này và đổi dòng import trong game_manager.py thành `from game.quiz import QuizBank`.
Tên class, tên hàm và các trường giống hệt Quiz thật (PR #31, game/quiz/bank.py) nên không phải sửa gì khác.

Python thuần: không import pygame hay file nào khác của game. Câu hỏi viết thẳng trong code, không đọc file JSON.
Đáp án đúng có thêm chữ "(correct)" để thử game cho nhanh.
"""

from dataclasses import dataclass

# Đổi thành True để thử trường hợp Quiz không có câu hỏi nào (màn hình bắt đầu báo lỗi)
EMPTY = False


@dataclass(frozen=True)
class Question:
    """Một câu hỏi. `answer` là vị trí đáp án đúng trong `choices`, đếm từ 0."""

    level: str
    topic: str
    text: str
    choices: tuple[str, ...]
    answer: int

    def is_correct(self, choice_index: int) -> bool:
        """True nếu người chơi chọn đúng. `choice_index` đếm từ 0: phím 1-4 thì truyền phím - 1."""
        return choice_index == self.answer


# Lấy theo bộ câu hỏi của PR #31. Mỗi cấp hai câu, để trả lời sai thì có câu khác cùng cấp;
# câu "Which sentence is correct?" có đáp án dài để thử xuống dòng
QUESTIONS = (
    Question(
        level="B1",
        topic="grammar",
        text="She has lived here ___ 2015.",
        choices=("for", "since (correct)", "from", "during"),
        answer=1,
    ),
    Question(
        level="A1",
        topic="daily life",
        text="What do you say when you meet someone in the morning?",
        choices=("Good night", "Good morning (correct)", "Goodbye", "Thank you"),
        answer=1,
    ),
    Question(
        level="A2",
        topic="vocabulary",
        text="What does 'expensive' mean?",
        choices=("costing a lot of money (correct)", "very cheap", "easy to find", "hard to carry"),
        answer=0,
    ),
    Question(
        level="B2",
        topic="grammar",
        text="By the time we arrived, the film ___.",
        choices=("already started", "has already started", "had already started (correct)", "was already starting"),
        answer=2,
    ),
    Question(
        level="C1",
        topic="grammar",
        text="Which sentence is correct?",
        choices=(
            "Hardly had she left when the phone rang. (correct)",
            "Hardly she had left when the phone rang.",
            "Hardly had she left than the phone rang.",
            "Hardly she left when did the phone ring.",
        ),
        answer=0,
    ),
    Question(
        level="A1",
        topic="grammar",
        text="She ___ a student.",
        choices=("is (correct)", "are", "am", "be"),
        answer=0,
    ),
    Question(
        level="A2",
        topic="grammar",
        text="Yesterday I ___ to the market.",
        choices=("go", "went (correct)", "goes", "going"),
        answer=1,
    ),
    Question(
        level="B1",
        topic="vocabulary",
        text="Which word is closest in meaning to 'reduce'?",
        choices=("increase", "decrease (correct)", "repeat", "explain"),
        answer=1,
    ),
    Question(
        level="B2",
        topic="vocabulary",
        text="Which word means 'unwilling to change your opinion'?",
        choices=("flexible", "generous", "stubborn (correct)", "curious"),
        answer=2,
    ),
    Question(
        level="C1",
        topic="grammar",
        text="Rarely ___ such a talented young pianist.",
        choices=("have I seen (correct)", "I have seen", "I saw", "seen I"),
        answer=0,
    ),
)


class QuizBank:
    """Trả lần lượt các câu của cấp được hỏi rồi quay vòng, không chọn ngẫu nhiên."""

    def __init__(self) -> None:
        self._next = 0

    @property
    def is_empty(self) -> bool:
        """True khi không có câu hỏi nào."""
        return EMPTY

    def get_question(self, level: str) -> Question | None:
        """Câu kế tiếp ở đúng cấp `level`; None khi không có câu nào ở cấp đó."""
        questions = [question for question in QUESTIONS if question.level == level]
        if EMPTY or not questions:
            return None
        question = questions[self._next % len(questions)]
        self._next += 1
        return question

    def new_round(self) -> None:
        """Bắt đầu lượt chơi mới: quay về câu đầu."""
        self._next = 0
