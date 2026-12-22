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
from pathlib import Path

from game.quiz import LEVELS, Question, QuizBank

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


class QuizBankTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def bank(self, content, *, raw: bool = False) -> tuple[QuizBank, str]:
        """Ghi `content` ra file tạm rồi dựng QuizBank; trả (bank, nội dung cảnh báo ở stderr)."""
        path = self.dir / "questions.json"
        path.write_text(content if raw else json.dumps(content), encoding="utf-8")
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            bank = QuizBank(path, rng=random.Random(1))
        return bank, err.getvalue()

    # --- File dữ liệu thật của game ---

    def test_real_data_file_is_valid_and_covers_every_level(self) -> None:
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            bank = QuizBank()
        self.assertEqual(err.getvalue(), "")  # không câu nào bị bỏ qua
        self.assertFalse(bank.is_empty)
        for level in LEVELS:
            question = bank.get_question(level)
            self.assertIsNotNone(question)
            self.assertEqual(question.level, level)

    def test_real_data_topics_and_answer_positions(self) -> None:
        """Topic chỉ là GRAMMAR hoặc VOCABULARY; đáp án đúng rải đều ở cả 4 vị trí."""
        rows = json.loads((ROOT / "data" / "quiz" / "questions.json").read_text(encoding="utf-8"))
        self.assertLessEqual({r["topic"] for r in rows}, {"GRAMMAR", "VOCABULARY"})
        for position in range(1, 5):
            used = sum(1 for r in rows if r["answer"] == position)
            self.assertGreaterEqual(used, len(rows) * 0.15, f"answer {position} is rare")

    # --- Trả câu hỏi ---

    def test_question_has_text_four_choices_answer_and_topic(self) -> None:
        bank, _ = self.bank([row("A1", "Q1", answer=3)])
        question = bank.get_question("A1")
        self.assertEqual(question.text, "Q1")
        self.assertEqual(question.choices, ("a", "b", "c", "d"))
        self.assertEqual(question.topic, "grammar")
        self.assertEqual(question.answer, 2)  # JSON ghi 3 (số thứ tự) -> chỉ số 2
        self.assertTrue(question.is_correct(2))
        self.assertFalse(question.is_correct(3))

    def test_json_answer_is_one_based(self) -> None:
        """Spec §8: answer là số thứ tự 1-4, 1 là lựa chọn đầu, 4 là lựa chọn cuối."""
        for number, expected_text in enumerate(("a", "b", "c", "d"), start=1):
            with self.subTest(answer=number):
                bank, _ = self.bank([row("A1", "q", answer=number)])
                question = bank.get_question("A1")
                self.assertEqual(question.choices[question.answer], expected_text)

    def test_returns_question_of_requested_level(self) -> None:
        bank, _ = self.bank([row("A1", "x"), row("B1", "y"), row("C1", "z")])
        self.assertEqual(bank.get_question("B1").level, "B1")

    def test_unknown_level_is_a_caller_bug(self) -> None:
        bank, _ = self.bank([row("A1", "x")])
        with self.assertRaises(ValueError):
            bank.get_question("Z9")

    # --- Không lặp câu trong cùng lượt ---

    def test_no_repeat_within_a_round(self) -> None:
        bank, _ = self.bank([row("A1", f"q{i}") for i in range(5)])
        got = [bank.get_question("A1") for _ in range(5)]
        self.assertEqual(len({q.text for q in got}), 5)  # 5 câu đầu đều khác nhau

    def test_exhausted_questions_may_repeat_instead_of_returning_none(self) -> None:
        """Spec §8: hết sạch thì cho lặp lại, None chỉ dành cho ngân hàng rỗng."""
        bank, _ = self.bank([row("A1", f"q{i}") for i in range(3)])
        first_pass = [bank.get_question("A1").text for _ in range(3)]
        self.assertEqual(len(set(first_pass)), 3)
        for _ in range(7):  # qua nhiều vòng vẫn luôn có câu
            self.assertIn(bank.get_question("A1").text, first_pass)

    def test_repeat_starts_a_fresh_pass_without_repeats_inside_it(self) -> None:
        bank, _ = self.bank([row("A1", f"q{i}") for i in range(4)])
        for _ in range(4):
            bank.get_question("A1")
        second_pass = [bank.get_question("A1").text for _ in range(4)]
        self.assertEqual(len(set(second_pass)), 4)  # vòng mới cũng không lặp trong vòng

    def test_new_round_forgets_asked_questions(self) -> None:
        """Hai câu: hỏi 1 câu rồi new_round thì câu đó phải có thể được hỏi lại ngay.

        Nếu new_round không xoá gì thì lần hỏi thứ hai luôn ra câu còn lại, không bao giờ
        trùng câu đầu. Seed cố định nên kết quả mỗi lần chạy giống nhau.
        """
        repeated = 0
        for seed in range(20):
            path = self.dir / "questions.json"
            path.write_text(json.dumps([row("A1", "x"), row("A1", "y")]), encoding="utf-8")
            bank = QuizBank(path, rng=random.Random(seed))
            first = bank.get_question("A1")
            bank.new_round()
            repeated += bank.get_question("A1") == first
        self.assertGreater(repeated, 0)

    # --- Hết câu ở cấp thì xuống cấp thấp hơn ---

    def test_falls_back_to_lower_level_when_level_is_used_up(self) -> None:
        bank, _ = self.bank([row("A2", "low"), row("B2", "high")])
        self.assertEqual(bank.get_question("B2").level, "B2")
        self.assertEqual(bank.get_question("B2").level, "A2")  # B2 hết, B1 trống -> A2
        self.assertIsNotNone(bank.get_question("B2"))  # hết sạch -> lặp lại, không phải None

    def test_falls_back_to_the_nearest_lower_level_first(self) -> None:
        """Có câu ở A1 và B1, hỏi B2 thì phải ra B1 trước, không nhảy thẳng xuống A1."""
        bank, _ = self.bank([row("A1", "easy"), row("B1", "middle")])
        self.assertEqual(bank.get_question("B2").text, "middle")
        self.assertEqual(bank.get_question("B2").text, "easy")

    def test_level_missing_from_file_falls_back_too(self) -> None:
        bank, _ = self.bank([row("A1", "easy")])
        self.assertEqual(bank.get_question("C1").level, "A1")

    def test_never_goes_up_to_a_higher_level(self) -> None:
        bank, _ = self.bank([row("C1", "hard")])
        self.assertFalse(bank.is_empty)
        self.assertIsNone(bank.get_question("A1"))  # không có câu nào ở A1 trở xuống

    # --- Kiểm tra câu hỏi hợp lệ ---

    def test_invalid_questions_are_skipped_with_a_warning(self) -> None:
        bad = [
            "not an object",
            {**row("A1", "bad level"), "level": "Z9"},
            {**row("A1", "three choices"), "choices": ["a", "b", "c"]},
            {**row("A1", "same choices"), "choices": ["a", "a", "b", "c"]},
            {**row("A1", "empty choice"), "choices": ["a", "b", "c", " "]},
            {**row("A1", "answer too big"), "answer": 5},
            {**row("A1", "answer is zero"), "answer": 0},
            {**row("A1", "answer is negative"), "answer": -1},
            {**row("A1", "answer is bool"), "answer": True},
            {**row("A1", "answer is text"), "answer": "1"},
            {**row("A1", "   ")},
            {k: v for k, v in row("A1", "no topic").items() if k != "topic"},
        ]
        bank, err = self.bank([*bad, row("A1", "good")])
        self.assertEqual(len(bank), 1)
        self.assertEqual(bank.get_question("A1").text, "good")
        self.assertEqual(err.count("skipped"), len(bad))

    def test_duplicate_question_text_is_skipped(self) -> None:
        bank, err = self.bank([row("A1", "same"), row("B1", "same")])
        self.assertEqual(len(bank), 1)
        self.assertIn("duplicate", err)

    def test_level_is_case_insensitive_and_text_is_trimmed(self) -> None:
        bank, _ = self.bank([row("b1", "  padded  ")])
        question = bank.get_question("B1")
        self.assertEqual((question.level, question.text), ("B1", "padded"))

    def test_file_with_utf8_bom_is_readable(self) -> None:
        path = self.dir / "questions.json"
        path.write_text(json.dumps([row("A1", "bom")]), encoding="utf-8-sig")
        with contextlib.redirect_stderr(io.StringIO()):
            bank = QuizBank(path)
        self.assertEqual(len(bank), 1)

    # --- Báo "không có câu hỏi hợp lệ" khi file hỏng hoặc trống ---

    def test_broken_or_empty_file_reports_no_valid_question(self) -> None:
        cases = {
            "empty list": ("[]", "no valid question"),
            "broken json": ("[{", "cannot read"),
            "not a list": ('{"a": 1}', "must be a JSON list"),
            "all invalid": (json.dumps([{"level": "A1"}]), "no valid question"),
        }
        for name, (content, warning) in cases.items():
            with self.subTest(name):
                bank, err = self.bank(content, raw=True)
                self.assertTrue(bank.is_empty)
                self.assertEqual(len(bank), 0)
                self.assertIsNone(bank.get_question("A1"))
                self.assertIn(warning, err)

    def test_missing_file_reports_no_valid_question(self) -> None:
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            bank = QuizBank(self.dir / "does_not_exist.json")
        self.assertTrue(bank.is_empty)
        self.assertIsNone(bank.get_question("C1"))
        self.assertIn("cannot read", err.getvalue())

    # --- Module độc lập ---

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

    def test_question_is_immutable(self) -> None:
        question = Question("A1", "t", "q", ("a", "b", "c", "d"), 0)
        with self.assertRaises(AttributeError):
            question.answer = 1  # type: ignore[misc]


if __name__ == "__main__":
    unittest.main()
