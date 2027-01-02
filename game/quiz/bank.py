"""Ngân hàng câu hỏi tiếng Anh: giữ các câu đọc từ MySQL và chọn câu theo cấp độ."""

import random

from sqlalchemy import Engine

from game.quiz.question import LEVELS, Question
from game.quiz.question_reader import read_questions


class QuizBank:
    """Giữ các câu hỏi và nhớ câu nào đã hỏi trong lượt."""

    def __init__(self, engine: Engine | None = None, random_generator: random.Random | None = None) -> None:
        """Không đọc được MySQL thì ngân hàng rỗng. Test truyền `engine` riêng và `random_generator` có seed."""
        self._engine = engine
        self._questions = read_questions(engine) or []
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
        Không có câu nào ở cấp `level` trở xuống thì lấy ở cấp cao hơn gần nhất.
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
        """Bắt đầu lượt mới: đọc lại câu hỏi để thấy thay đổi từ Quiz Manager, và các câu đã hỏi được hỏi lại.

        Không đọc được MySQL thì dùng tiếp các câu đang có.
        """
        questions = read_questions(self._engine)
        if questions is not None:  # danh sách rỗng nghĩa là bảng đã bị xoá hết câu, vẫn phải nhận
            self._questions = questions
        self._asked_questions.clear()
