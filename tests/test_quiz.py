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
from pathlib import Path
from unittest import mock

from sqlalchemy import Engine, Executable, create_engine, delete, make_url, text, update
from sqlalchemy.orm import Session

from game.quiz import Question, QuizBank, database
from game.quiz.database import Base, QuestionRow, open_database, read_questions
from quiz_manager.config import load_database_uri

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

    def test_empty_table_gives_an_empty_list_and_a_warning(self) -> None:
        questions, warning = self.read(make_engine())
        self.assertEqual(questions, [])
        self.assertIn("table is empty", warning)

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

    def test_quiz_manager_understands_the_same_connection_file(self) -> None:
        password = "my p@ss+:/%#1"
        self.use_connection_file(json.dumps({**self.SETTINGS, "password": password}), "utf-8-sig")
        with mock.patch("quiz_manager.config.DB_CONFIG_PATH", database.CONNECTION_FILE):
            uri, error = load_database_uri()
        self.assertIsNone(error)
        self.assertEqual(make_url(uri).password, password)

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
    """Lấy câu theo cấp độ và đọc lại câu hỏi ở mỗi lượt mới."""

    def bank(self, *rows: dict, rng: random.Random | None = None) -> QuizBank:
        """Dựng QuizBank từ một bảng có sẵn `rows`."""
        return QuizBank(make_engine(*rows), rng)

    def change_table(self, engine: Engine, statement: Executable) -> None:
        """Đổi dữ liệu trong bảng, như khi sửa bằng Quiz Manager."""
        with engine.begin() as connection:
            connection.execute(statement)

    def new_round_without_warning_text(self, bank: QuizBank) -> None:
        """Bắt đầu lượt mới mà không để cảnh báo lẫn vào kết quả test."""
        with contextlib.redirect_stderr(io.StringIO()):
            bank.new_round()

    def test_get_question_returns_a_question_of_the_requested_level(self) -> None:
        bank = self.bank(*[{"level": level} for level in ("A1", "B1", "C1")])
        self.assertEqual(bank.get_question("B1").level, "B1")

    def test_get_question_is_random_and_repeatable_with_a_seed(self) -> None:
        rows = [{"question_text": f"q{i}"} for i in range(20)]
        first, second = (self.bank(*rows, rng=random.Random(1)) for _ in range(2))
        picks = [first.get_question("A1").text for _ in range(20)]
        self.assertEqual(picks, [second.get_question("A1").text for _ in range(20)])
        self.assertNotEqual(picks, [f"q{i}" for i in range(20)])

    def test_get_question_never_uses_a_higher_level_when_the_level_has_questions(self) -> None:
        bank = self.bank(*[{"level": level} for level in ("A1", "A2")])
        self.assertEqual([bank.get_question("A1").level for _ in range(3)], ["A1", "A1", "A1"])

    def test_uses_the_nearest_higher_level_when_the_level_and_below_are_empty(self) -> None:
        bank = self.bank(*[{"level": level} for level in ("C1", "B1")])
        # Hết câu B1 thì lặp lại B1, không lên tới C1
        self.assertEqual([bank.get_question(level).level for level in ("A1", "A2", "A1")], ["B1", "B1", "B1"])

    def test_get_question_returns_none_only_when_the_bank_is_empty(self) -> None:
        with contextlib.redirect_stderr(io.StringIO()):
            bank = self.bank()
        self.assertIsNone(bank.get_question("A1"))

    def test_get_question_rejects_an_unknown_level(self) -> None:
        with self.assertRaises(ValueError):
            self.bank({}).get_question("Z9")

    def test_questions_do_not_repeat_until_new_round(self) -> None:
        bank = self.bank(*[{"question_text": f"q{i}"} for i in range(5)])
        everything = {f"q{i}" for i in range(5)}
        self.assertEqual({bank.get_question("A1").text for _ in range(5)}, everything)
        bank.new_round()
        self.assertEqual({bank.get_question("A1").text for _ in range(5)}, everything)

    def test_falls_back_to_the_nearest_lower_level_then_repeats(self) -> None:
        bank = self.bank(*[{"level": level} for level in ("A1", "C1", "A2", "B2")])
        levels = [bank.get_question("B2").level for _ in range(6)]
        self.assertEqual(levels, ["B2", "A2", "A1", "B2", "A2", "A1"])

    def test_repeating_keeps_higher_levels_marked_as_asked(self) -> None:
        bank = self.bank(*[{"level": level} for level in ("A1", "A2", "B1")])
        levels = [bank.get_question(level).level for level in ("B1", "A1", "A1", "B1")]
        self.assertEqual(levels, ["B1", "A1", "A1", "A2"])

    def test_new_round_reads_the_questions_again(self) -> None:
        engine = make_engine({"question_text": "old"})
        bank = QuizBank(engine)
        self.change_table(engine, update(QuestionRow).values(question_text="new"))
        self.assertEqual(bank.get_question("A1").text, "old")
        bank.new_round()
        self.assertEqual(bank.get_question("A1").text, "new")

    def test_new_round_keeps_the_questions_when_the_database_is_gone(self) -> None:
        engine = make_engine({})
        bank = QuizBank(engine)
        Base.metadata.drop_all(engine)
        self.new_round_without_warning_text(bank)
        self.assertEqual(bank.get_question("A1").text, "q")

    def test_new_round_empties_the_bank_when_every_question_was_deleted(self) -> None:
        engine = make_engine({})
        bank = QuizBank(engine)
        self.change_table(engine, delete(QuestionRow))
        self.new_round_without_warning_text(bank)
        self.assertTrue(bank.is_empty)

    def test_no_database_gives_an_empty_bank(self) -> None:
        with contextlib.redirect_stderr(io.StringIO()):
            bank = QuizBank(create_engine("sqlite://"))  # không có bảng nào
        self.assertTrue(bank.is_empty)
        self.assertIsNone(bank.get_question("A1"))


if __name__ == "__main__":
    unittest.main()
