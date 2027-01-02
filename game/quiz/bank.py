"""Ngân hàng câu hỏi tiếng Anh: giữ các câu lấy từ Quiz Manager và chọn câu theo cấp độ."""

import random

from game.quiz.question import LEVELS, Question
from game.quiz.question_reader import read_questions


class QuizBank:
    """Giữ các câu hỏi và nhớ câu nào đã hỏi trong lượt."""

    def __init__(self, server_url: str, random_generator: random.Random | None = None) -> None:
        """Không lấy được câu hỏi từ Quiz Manager thì ngân hàng rỗng. Test truyền `random_generator` có seed."""
        self._server_url = server_url
        self._questions = read_questions(server_url) or []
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
        """Bắt đầu lượt mới: lấy lại câu hỏi để thấy thay đổi từ Quiz Manager, và các câu đã hỏi được hỏi lại.

        Không lấy được thì dùng tiếp các câu đang có.
        """
        questions = read_questions(self._server_url)
        if questions is not None:  # danh sách rỗng nghĩa là các câu đã bị xoá hết, vẫn phải nhận
            self._questions = questions
        self._asked_questions.clear()
