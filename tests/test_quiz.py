"""Unit test cho module quiz (`game/quiz/`).

Chạy ở thư mục gốc của repo: `python -m unittest -v`.
"""

import subprocess
import sys
import unittest
from pathlib import Path

from game.quiz import Question
from game.quiz.bank import _problem

ROOT = Path(__file__).resolve().parent.parent


def row(level: str, text: str, answer: int = 1) -> dict:
    """Một câu hỏi hợp lệ để dựng file JSON cho test (`answer` đếm 1-4 như trong file JSON)."""
    return {
        "level": level,
        "topic": "grammar",
        "question": text,
        "choices": ["a", "b", "c", "d"],
        "answer": answer,
    }


class QuestionRulesTest(unittest.TestCase):
    """Quiz 1: một câu hỏi thế nào là hợp lệ."""

    def test_valid_row_has_no_problem(self) -> None:
        self.assertIsNone(_problem(row("A1", "q")))

    def test_invalid_rows_have_a_reason(self) -> None:
        bad = {
            "not an object": "not an object",
            "bad level": {**row("A1", "q"), "level": "Z9"},
            "three choices": {**row("A1", "q"), "choices": ["a", "b", "c"]},
            "same choices": {**row("A1", "q"), "choices": ["a", "a", "b", "c"]},
            "empty choice": {**row("A1", "q"), "choices": ["a", "b", "c", " "]},
            "answer too big": {**row("A1", "q"), "answer": 5},
            "answer is zero": {**row("A1", "q"), "answer": 0},
            "answer is negative": {**row("A1", "q"), "answer": -1},
            "answer is bool": {**row("A1", "q"), "answer": True},
            "answer is text": {**row("A1", "q"), "answer": "1"},
            "empty question": {**row("A1", "   ")},
            "no topic": {k: v for k, v in row("A1", "q").items() if k != "topic"},
        }
        for name, value in bad.items():
            with self.subTest(name):
                self.assertIsInstance(_problem(value), str)

    def test_answer_is_a_number_from_1_to_4(self) -> None:
        for number in (1, 2, 3, 4):
            with self.subTest(answer=number):
                self.assertIsNone(_problem(row("A1", "q", answer=number)))

    def test_level_is_case_insensitive(self) -> None:
        self.assertIsNone(_problem(row("b1", "q")))

    def test_is_correct_uses_a_zero_based_index(self) -> None:
        question = Question("A1", "t", "q", ("a", "b", "c", "d"), 2)
        self.assertTrue(question.is_correct(2))
        self.assertFalse(question.is_correct(3))

    def test_question_is_immutable(self) -> None:
        question = Question("A1", "t", "q", ("a", "b", "c", "d"), 0)
        with self.assertRaises(AttributeError):
            question.answer = 1  # type: ignore[misc]

    def test_module_is_pure_python(self) -> None:
        code = (
            "import sys, game.quiz; "
            "print(sorted(m for m in sys.modules "
            "if m.startswith(('pygame', 'game.core', 'game.manager', 'game.events'))))"
        )
        result = subprocess.run(
            [sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, check=True
        )
        self.assertEqual(result.stdout.strip(), "[]")


if __name__ == "__main__":
    unittest.main()
