"""Unit test cho module quiz. Chạy ở thư mục gốc: `python -m unittest -v`."""

import contextlib
import io
import json
import random
import socket
import subprocess
import sys
import tempfile
import time
import unittest
from collections import Counter
from pathlib import Path
from unittest import mock

from sqlalchemy import Engine, create_engine, text
from sqlalchemy.orm import Session

from game.quiz import LEVELS, Question, QuizBank
from game.quiz.bank import QUESTIONS_FILE
from game.quiz.database import Base, QuestionRow, open_database, read_questions

ROOT = Path(__file__).resolve().parent.parent

GOOD_ROW = {
    "level": "A1",
    "topic": "GRAMMAR",
    "question_text": "q",
    "option_1": "a",
    "option_2": "b",
    "option_3": "c",
    "option_4": "d",
    "correct_index": 1,
}


def make_engine(*rows: dict) -> Engine:
    """Database SQLite trong bộ nhớ, thay cho MySQL. Mỗi dòng chỉ cần ghi chỗ khác `GOOD_ROW`."""
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        session.add_all([QuestionRow(**{**GOOD_ROW, **row}) for row in rows])
        session.commit()
    return engine


class QuestionTest(unittest.TestCase):
    """Cấu trúc của một câu hỏi."""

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
            "if m.startswith(('pygame', 'flask', 'quiz_manager', 'game.core', 'game.manager', 'game.events'))))"
        )
        result = subprocess.run(
            [sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, check=True
        )
        self.assertEqual(result.stdout.strip(), "[]")


class ReadQuestionsTest(unittest.TestCase):
    """Đọc bảng `questions` và báo lỗi khi không đọc được."""

    SETTINGS = {"host": "127.0.0.1", "user": "u", "password": "secret-password", "database": "d"}

    def read(self, engine: Engine | None = None) -> tuple[list[Question] | None, str]:
        """Trả về kết quả đọc và phần cảnh báo in ra terminal."""
        warning = io.StringIO()
        with contextlib.redirect_stderr(warning):
            questions = read_questions(engine)
        return questions, warning.getvalue()

    def use_connection_file(self, content: str | None, encoding: str = "utf-8") -> None:
        """Cho module đọc một file kết nối tạm thay cho data/connection.json. None: file không tồn tại."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = Path(folder.name) / "connection.json"
        if content is not None:
            path.write_text(content, encoding=encoding)
        patcher = mock.patch("game.quiz.database.CONNECTION_FILE", path)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_reads_rows_and_converts_answer_to_zero_based(self) -> None:
        questions, warning = self.read(make_engine({"correct_index": 4}))
        self.assertEqual(questions, [Question("A1", "GRAMMAR", "q", ("a", "b", "c", "d"), 3)])
        self.assertEqual(warning, "")

    def test_levels_the_game_does_not_have_are_skipped_with_a_warning(self) -> None:
        questions, warning = self.read(make_engine({"level": "C2"}, {}))
        self.assertEqual([question.level for question in questions], ["A1"])
        self.assertIn("C2", warning)

    def test_empty_table_gives_an_empty_list(self) -> None:
        self.assertEqual(self.read(make_engine()), ([], ""))

    def test_missing_or_old_table_gives_none_and_a_warning(self) -> None:
        # Bảng của PR #78 có cột `question`, nay là `question_text`
        old_table = "CREATE TABLE questions (id INTEGER PRIMARY KEY, level TEXT, question TEXT)"
        for create_table in (None, old_table):
            with self.subTest(create_table=create_table):
                engine = create_engine("sqlite://")
                if create_table:
                    with engine.begin() as connection:
                        connection.execute(text(create_table))
                questions, warning = self.read(engine)
                self.assertIsNone(questions)
                self.assertIn("quiz_manager/schema.sql", warning)

    def test_bad_connection_file_gives_none_and_a_warning(self) -> None:
        bad_port = json.dumps({**self.SETTINGS, "port": "abc"})
        for content in (None, "", "[]", "{}", bad_port):
            with self.subTest(content=content):
                self.use_connection_file(content)
                questions, warning = self.read()
                self.assertIsNone(questions)
                self.assertIn("data/connection.json", warning)

    def test_connection_file_with_bom_and_special_password(self) -> None:
        self.use_connection_file(json.dumps({**self.SETTINGS, "password": "p@ss:/%#1"}), "utf-8-sig")
        url = open_database().url
        self.assertEqual((url.password, url.port), ("p@ss:/%#1", 3306))

    def test_mysql_not_running_explains_what_to_check_without_the_password(self) -> None:
        with socket.create_server(("127.0.0.1", 0)) as server:
            closed_port = server.getsockname()[1]  # ra khỏi `with` là cổng này không còn ai nghe
        self.use_connection_file(json.dumps({**self.SETTINGS, "port": closed_port}))
        questions, warning = self.read()
        self.assertIsNone(questions)
        self.assertIn("Check that MySQL is running", warning)
        self.assertNotIn("secret-password", warning)

    def test_mysql_that_never_answers_is_given_up_after_3_seconds(self) -> None:
        with socket.create_server(("127.0.0.1", 0)) as server:  # nhận kết nối nhưng không trả lời
            self.use_connection_file(json.dumps({**self.SETTINGS, "port": server.getsockname()[1]}))
            start = time.monotonic()
            questions, _ = self.read()
            elapsed = time.monotonic() - start
        self.assertIsNone(questions)
        self.assertLess(elapsed, 6)


class QuizBankTest(unittest.TestCase):
    """Đọc file JSON và lấy câu theo cấp độ."""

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
    """File dữ liệu thật data/quiz/questions.json."""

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
