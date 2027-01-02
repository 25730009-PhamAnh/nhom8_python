"""Unit test cho module quiz. Chạy ở thư mục gốc: `python -m unittest -v`."""

import contextlib
import io
import json
import os
import random
import socket
import subprocess
import sys
import threading
import time
import unittest
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from unittest import mock

from game.quiz import Question, QuizBank
from game.quiz.question_reader import read_questions

ROOT = Path(__file__).resolve().parent.parent

GOOD_ITEM = {
    "level": "A1",
    "topic": "GRAMMAR",
    "question_text": "q",
    "option_1": "a",
    "option_2": "b",
    "option_3": "c",
    "option_4": "d",
    "correct_index": 1,
}


class FakeQuizManager:
    """Server giả, trả lời /api/questions như Quiz Manager thật. Mỗi câu chỉ cần ghi chỗ khác `GOOD_ITEM`."""

    def __init__(self, *items: dict) -> None:
        self.status = 200
        self.set_items(*items)
        fake = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self) -> None:
                self.send_response(fake.status if self.path == "/api/questions" else 404)
                self.end_headers()
                self.wfile.write(fake.body.encode("utf-8"))

            def log_message(self, *args: object) -> None:
                """Không in từng yêu cầu ra terminal."""

        self._server = HTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self._server.server_port}"
        threading.Thread(target=self._server.serve_forever, args=(0.01,), daemon=True).start()

    def set_items(self, *items: dict) -> None:
        """Đổi danh sách câu hỏi, như khi sửa trong Quiz Manager."""
        self.body = json.dumps({"items": [{**GOOD_ITEM, **item} for item in items]})

    def stop(self) -> None:
        """Tắt server. Gọi nhiều lần cũng được."""
        self._server.shutdown()
        self._server.server_close()


class FakeServerTestCase(unittest.TestCase):
    """Phần dùng chung: bật server giả và tự tắt khi test xong."""

    def start_server(self, *items: dict) -> FakeQuizManager:
        server = FakeQuizManager(*items)
        self.addCleanup(server.stop)
        return server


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
            "if m.startswith(('pygame', 'flask', 'sqlalchemy', 'mysql', 'quiz_manager', 'game.core', 'game.manager', 'game.events'))))"
        )
        result = subprocess.run(
            [sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True, check=True
        )
        self.assertEqual(result.stdout.strip(), "[]")


class ReadQuestionsTest(FakeServerTestCase):
    """Lấy câu hỏi từ Quiz Manager và báo lỗi khi không lấy được."""

    def read(self, server_url: str) -> tuple[list[Question] | None, str]:
        """Trả về kết quả đọc và phần cảnh báo in ra terminal."""
        warning = io.StringIO()
        with contextlib.redirect_stderr(warning):
            questions = read_questions(server_url)
        return questions, warning.getvalue()

    def closed_url(self) -> str:
        """Địa chỉ không có chương trình nào nghe."""
        with socket.create_server(("127.0.0.1", 0)) as server:
            return f"http://127.0.0.1:{server.getsockname()[1]}"

    def test_reads_items_and_converts_answer_to_zero_based(self) -> None:
        questions, warning = self.read(self.start_server({"correct_index": 4}).url)
        self.assertEqual(questions, [Question("A1", "GRAMMAR", "q", ("a", "b", "c", "d"), 3)])
        self.assertEqual(warning, "")

    def test_server_url_may_end_with_a_slash(self) -> None:
        questions, _ = self.read(self.start_server({}).url + "/")
        self.assertEqual(len(questions), 1)

    def test_levels_the_game_does_not_have_are_skipped_with_a_warning(self) -> None:
        questions, warning = self.read(self.start_server({"level": "C2"}, {}).url)
        self.assertEqual([question.level for question in questions], ["A1"])
        self.assertIn("C2", warning)

    def test_no_questions_gives_an_empty_list_and_a_warning(self) -> None:
        questions, warning = self.read(self.start_server().url)
        self.assertEqual(questions, [])
        self.assertIn("has no questions", warning)

    def test_server_not_running_explains_how_to_start_it(self) -> None:
        questions, warning = self.read(self.closed_url())
        self.assertIsNone(questions)
        self.assertIn("python -m quiz_manager", warning)

    def test_server_error_shows_the_reason_from_the_server(self) -> None:
        server = self.start_server()
        server.status, server.body = 503, json.dumps({"error": "MySQL is off"})
        questions, warning = self.read(server.url)
        self.assertIsNone(questions)
        self.assertIn("MySQL is off", warning)
        self.assertNotIn("python -m quiz_manager", warning)  # server đang chạy, không bảo bật nữa

    def test_unusable_replies_give_none_and_a_warning(self) -> None:
        server = self.start_server()
        for status in (200, 500):
            for body in ("", "<html>", "[]", "{}", '{"items": [{"level": "A1"}]}', '{"items": [1]}'):
                with self.subTest(status=status, body=body):
                    server.status, server.body = status, body
                    questions, warning = self.read(server.url)
                    self.assertIsNone(questions)
                    self.assertIn("cannot read questions", warning)

    def test_another_program_on_the_port_gives_none(self) -> None:
        with socket.create_server(("127.0.0.1", 0)) as server:

            def reply_without_http() -> None:
                connection, _ = server.accept()
                with connection:
                    connection.recv(1024)
                    connection.sendall(b"not http\r\n")

            threading.Thread(target=reply_without_http, daemon=True).start()
            questions, _ = self.read(f"http://127.0.0.1:{server.getsockname()[1]}")
        self.assertIsNone(questions)

    def test_proxy_settings_of_the_computer_are_ignored(self) -> None:
        server = self.start_server({})
        with mock.patch.dict(os.environ, {"http_proxy": self.closed_url(), "no_proxy": ""}):
            questions, _ = self.read(server.url)
        self.assertEqual(len(questions), 1)

    def test_server_that_never_answers_is_given_up_after_3_seconds(self) -> None:
        with socket.create_server(("127.0.0.1", 0)) as server:  # nhận kết nối nhưng không trả lời
            start = time.monotonic()
            questions, _ = self.read(f"http://127.0.0.1:{server.getsockname()[1]}")
            elapsed = time.monotonic() - start
        self.assertIsNone(questions)
        self.assertLess(elapsed, 6)


class QuizBankTest(FakeServerTestCase):
    """Lấy câu theo cấp độ và đọc lại câu hỏi ở mỗi lượt mới."""

    def bank(self, *items: dict, rng: random.Random | None = None) -> QuizBank:
        """Dựng QuizBank với các câu `items` lấy từ server giả."""
        return QuizBank(self.start_server(*items).url, rng)

    def new_round_without_warning_text(self, bank: QuizBank) -> None:
        """Bắt đầu lượt mới mà không để cảnh báo lẫn vào kết quả test."""
        with contextlib.redirect_stderr(io.StringIO()):
            bank.new_round()

    def test_get_question_returns_a_question_of_the_requested_level(self) -> None:
        bank = self.bank(*[{"level": level} for level in ("A1", "B1", "C1")])
        self.assertEqual(bank.get_question("B1").level, "B1")

    def test_get_question_is_random_and_repeatable_with_a_seed(self) -> None:
        items = [{"question_text": f"q{i}"} for i in range(20)]
        first, second = (self.bank(*items, rng=random.Random(1)) for _ in range(2))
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
        server = self.start_server({"question_text": "old"})
        bank = QuizBank(server.url)
        server.set_items({"question_text": "new"})
        self.assertEqual(bank.get_question("A1").text, "old")
        bank.new_round()
        self.assertEqual(bank.get_question("A1").text, "new")

    def test_new_round_keeps_the_questions_when_the_server_is_gone(self) -> None:
        server = self.start_server({})
        bank = QuizBank(server.url)
        server.stop()
        self.new_round_without_warning_text(bank)
        self.assertEqual(bank.get_question("A1").text, "q")

    def test_new_round_empties_the_bank_when_every_question_was_deleted(self) -> None:
        server = self.start_server({})
        bank = QuizBank(server.url)
        server.set_items()
        self.new_round_without_warning_text(bank)
        self.assertTrue(bank.is_empty)

    def test_no_server_gives_an_empty_bank(self) -> None:
        server = self.start_server({})
        server.stop()
        with contextlib.redirect_stderr(io.StringIO()):
            bank = QuizBank(server.url)
        self.assertTrue(bank.is_empty)
        self.assertIsNone(bank.get_question("A1"))


if __name__ == "__main__":
    unittest.main()
