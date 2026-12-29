"""Kiểm thử validator câu hỏi không phụ thuộc Flask hoặc MySQL."""

import subprocess
import sys
import unittest

from quiz_manager.validator import validate_question


class QuestionValidatorTest(unittest.TestCase):
    def valid_input(self) -> dict[str, object]:
        return {
            "level": " b1 ",
            "topic": " grammar ",
            "question": "  Pick the correct answer.  ",
            "choice_1": " one ",
            "choice_2": " two ",
            "choice_3": " three ",
            "choice_4": " four ",
            "answer": "3",
        }

    def test_normalizes_valid_question(self) -> None:
        question, errors = validate_question(self.valid_input())

        self.assertEqual(errors, {})
        self.assertEqual(
            question,
            {
                "level": "B1",
                "topic": "GRAMMAR",
                "question": "Pick the correct answer.",
                "choices": ("one", "two", "three", "four"),
                "answer": 3,
            },
        )

    def test_reports_errors_for_missing_or_invalid_fields(self) -> None:
        raw = self.valid_input()
        raw.update(
            level="Z9",
            topic="OTHER",
            question=" ",
            choice_2="",
            choice_3="a" * 46,
            answer="5",
        )
        question, errors = validate_question(raw)

        self.assertIsNone(question)
        self.assertIn("level", errors)
        self.assertIn("topic", errors)
        self.assertIn("question", errors)
        self.assertIn("choice_2", errors)
        self.assertIn("choice_3", errors)
        self.assertIn("answer", errors)

    def test_duplicate_choices_are_case_insensitive(self) -> None:
        raw = self.valid_input()
        raw["choice_1"] = "Blue"
        raw["choice_4"] = " blue "

        question, errors = validate_question(raw)

        self.assertIsNone(question)
        self.assertIn("khác nhau", errors["choice_1"][0])
        self.assertIn("khác nhau", errors["choice_4"][0])

    def test_length_limits_accept_exact_maximum_and_reject_overflow(self) -> None:
        raw = self.valid_input()
        raw["question"] = "q" * 200
        raw["choice_1"] = "a" * 45
        question, errors = validate_question(raw)
        self.assertIsNotNone(question)
        self.assertEqual(errors, {})

        raw["question"] = "q" * 201
        raw["choice_1"] = "a" * 46
        question, errors = validate_question(raw)
        self.assertIsNone(question)
        self.assertIn("question", errors)
        self.assertIn("choice_1", errors)

    def test_answer_must_be_an_integer_from_one_to_four(self) -> None:
        for answer in ("1.5", "5", True, None):
            with self.subTest(answer=answer):
                raw = self.valid_input()
                raw["answer"] = answer
                question, errors = validate_question(raw)
                self.assertIsNone(question)
                self.assertIn("answer", errors)

    def test_validator_import_does_not_load_flask_or_mysql(self) -> None:
        code = (
            "import sys; import quiz_manager.validator; "
            "print(any(name == 'flask' or name.startswith('mysql') for name in sys.modules))"
        )
        result = subprocess.run(
            [sys.executable, "-c", code],
            capture_output=True,
            text=True,
            check=True,
        )

        self.assertEqual(result.stdout.strip(), "False")


if __name__ == "__main__":
    unittest.main()
