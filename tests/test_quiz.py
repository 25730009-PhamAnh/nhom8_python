"""Unit test cho module quiz (`game/quiz/`).

Chạy ở thư mục gốc của repo: `python -m unittest -v`.
"""

import contextlib
import io
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from game.quiz import Question, QuizBank

ROOT = Path(__file__).resolve().parent.parent


class QuestionTest(unittest.TestCase):
    """Quiz 1: cấu trúc của một câu hỏi."""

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


class QuizBankTest(unittest.TestCase):
    """Quiz 2: đọc file JSON và bỏ qua câu sai định dạng."""

    GOOD = {"level": "A1", "topic": "GRAMMAR", "question": "q", "choices": ["a", "b", "c", "d"], "answer": 1}

    def bank(self, content: str, encoding: str = "utf-8") -> QuizBank:
        """Ghi `content` ra file tạm rồi dựng QuizBank từ file đó."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "questions.json"
            path.write_text(content, encoding=encoding)
            with contextlib.redirect_stderr(io.StringIO()):
                return QuizBank(path)

    def test_loads_questions_and_converts_answer_to_zero_based(self) -> None:
        bank = self.bank(json.dumps([{**self.GOOD, "answer": 4}]))
        self.assertEqual(bank._questions, [Question("A1", "GRAMMAR", "q", ("a", "b", "c", "d"), 3)])

    def test_badly_formatted_questions_are_skipped(self) -> None:
        bad = [
            "not an object",
            {"level": "A1"},
            {**self.GOOD, "level": "Z9"},
            {**self.GOOD, "choices": ["a", "b", "c"]},
            {**self.GOOD, "answer": 0},
            {**self.GOOD, "answer": 5},
            {**self.GOOD, "answer": "1"},
        ]
        for row in bad:
            with self.subTest(row=row):
                self.assertEqual(len(self.bank(json.dumps([row, self.GOOD]))), 1)

    def test_broken_or_empty_file_gives_an_empty_bank(self) -> None:
        for content in ("", "[{", "[]", "{}", "5"):
            with self.subTest(content=content):
                self.assertTrue(self.bank(content).is_empty)

    def test_missing_file_gives_an_empty_bank_and_a_warning(self) -> None:
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            bank = QuizBank("does_not_exist.json")
        self.assertTrue(bank.is_empty)
        self.assertIn("cannot read quiz file", err.getvalue())

    def test_file_with_bom_is_readable(self) -> None:
        self.assertFalse(self.bank(json.dumps([self.GOOD]), "utf-8-sig").is_empty)


if __name__ == "__main__":
    unittest.main()
