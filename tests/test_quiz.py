"""Unit test cho module quiz (`game/quiz/`).

Chạy ở thư mục gốc của repo: `python -m unittest -v`.
"""

import contextlib
import io
import json
import random
import subprocess
import sys
import tempfile
import unittest
from collections import Counter
from pathlib import Path

from game.quiz import LEVELS, Question, QuizBank
from game.quiz.bank import QUESTIONS_FILE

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
    """Quiz 2-5: đọc file JSON, bỏ qua câu sai định dạng, lấy câu theo cấp độ, không lặp câu, lùi cấp."""

    GOOD = {"level": "A1", "topic": "GRAMMAR", "question": "q", "choices": ["a", "b", "c", "d"], "answer": 1}

    def bank(self, content: str, encoding: str = "utf-8", rng: random.Random | None = None) -> QuizBank:
        """Ghi `content` ra file tạm rồi dựng QuizBank từ file đó."""
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "questions.json"
            path.write_text(content, encoding=encoding)
            with contextlib.redirect_stderr(io.StringIO()):
                return QuizBank(path, rng)

    def test_loads_questions_and_converts_answer_to_zero_based(self) -> None:
        bank = self.bank(json.dumps([{**self.GOOD, "answer": 4}]))
        self.assertEqual(bank._questions, [Question("A1", "GRAMMAR", "q", ("a", "b", "c", "d"), 3)])

    def test_badly_formatted_questions_are_skipped(self) -> None:
        bad = [
            "not an object",
            {"level": "A1"},
            {**self.GOOD, "level": "Z9"},
            {**self.GOOD, "topic": None},
            {**self.GOOD, "question": 5},
            {**self.GOOD, "choices": [1, 2, 3, 4]},
            {**self.GOOD, "choices": ["a", "b", "c"]},
            {**self.GOOD, "answer": 0},
            {**self.GOOD, "answer": 5},
            {**self.GOOD, "answer": "1"},
            {**self.GOOD, "answer": 1.0},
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

    def test_get_question_returns_a_question_of_the_requested_level(self) -> None:
        bank = self.bank(json.dumps([{**self.GOOD, "level": level} for level in ("A1", "B1", "C1")]))
        self.assertEqual(bank.get_question("B1").level, "B1")

    def test_get_question_is_random_and_repeatable_with_a_seed(self) -> None:
        content = json.dumps([{**self.GOOD, "question": f"q{i}"} for i in range(20)])
        first, second = (self.bank(content, rng=random.Random(1)) for _ in range(2))
        picks = [first.get_question("A1").text for _ in range(20)]
        self.assertEqual(picks, [second.get_question("A1").text for _ in range(20)])
        self.assertNotEqual(picks, [f"q{i}" for i in range(20)])

    def test_get_question_never_uses_a_higher_level_when_the_level_has_questions(self) -> None:
        bank = self.bank(json.dumps([{**self.GOOD, "level": level} for level in ("A1", "A2")]))
        self.assertEqual([bank.get_question("A1").level for _ in range(3)], ["A1", "A1", "A1"])

    def test_uses_the_nearest_higher_level_when_the_level_and_below_are_empty(self) -> None:
        bank = self.bank(json.dumps([{**self.GOOD, "level": level} for level in ("C1", "B1")]))
        # Hết câu B1 thì lặp lại B1, không lên tới C1
        self.assertEqual([bank.get_question(level).level for level in ("A1", "A2", "A1")], ["B1", "B1", "B1"])

    def test_get_question_returns_none_only_when_the_bank_is_empty(self) -> None:
        self.assertIsNone(self.bank("[]").get_question("A1"))

    def test_get_question_rejects_an_unknown_level(self) -> None:
        with self.assertRaises(ValueError):
            self.bank(json.dumps([self.GOOD])).get_question("Z9")

    def test_questions_do_not_repeat_until_new_round(self) -> None:
        bank = self.bank(json.dumps([{**self.GOOD, "question": f"q{i}"} for i in range(5)]))
        everything = {f"q{i}" for i in range(5)}
        self.assertEqual({bank.get_question("A1").text for _ in range(5)}, everything)
        bank.new_round()
        self.assertEqual({bank.get_question("A1").text for _ in range(5)}, everything)

    def test_falls_back_to_the_nearest_lower_level_then_repeats(self) -> None:
        bank = self.bank(json.dumps([{**self.GOOD, "level": level} for level in ("A1", "C1", "A2", "B2")]))
        levels = [bank.get_question("B2").level for _ in range(6)]
        self.assertEqual(levels, ["B2", "A2", "A1", "B2", "A2", "A1"])

    def test_repeating_keeps_higher_levels_marked_as_asked(self) -> None:
        bank = self.bank(json.dumps([{**self.GOOD, "level": level} for level in ("A1", "A2", "B1")]))
        levels = [bank.get_question(level).level for level in ("B1", "A1", "A1", "B1")]
        self.assertEqual(levels, ["B1", "A1", "A1", "A2"])


class RealDataTest(unittest.TestCase):
    """Quiz 6: file dữ liệu thật data/quiz/questions.json."""

    def test_real_file_has_100_valid_and_balanced_questions(self) -> None:
        bank = QuizBank()
        questions = bank._questions
        self.assertEqual(len(json.loads(QUESTIONS_FILE.read_text(encoding="utf-8"))), 100)
        self.assertEqual(len(bank), 100)  # không câu nào bị bỏ qua
        self.assertEqual(len({q.text for q in questions}), 100)  # không câu nào trùng
        topics = Counter((q.level, q.topic) for q in questions)
        self.assertEqual(topics, {(level, topic): 10 for level in LEVELS for topic in ("GRAMMAR", "VOCABULARY")})
        self.assertEqual(Counter(q.answer for q in questions), {0: 25, 1: 25, 2: 25, 3: 25})


if __name__ == "__main__":
    unittest.main()
