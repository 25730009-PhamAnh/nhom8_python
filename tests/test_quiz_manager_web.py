"""Kiểm thử trang danh sách Quiz Manager bằng Flask test client."""

import unittest
from unittest import mock

import mysql.connector

from quiz_manager.app import app
from quiz_manager.__main__ import main
from quiz_manager.repository import list_questions


class QuizManagerPageTest(unittest.TestCase):
    def setUp(self) -> None:
        app.config.update(TESTING=True)
        self.client = app.test_client()

    def test_lists_question_details_and_total_in_vietnamese(self) -> None:
        questions = [
            {
                "id": 1,
                "level": "B1",
                "topic": "GRAMMAR",
                "question": "She has lived here ___ 2015.",
                "answer_text": "since",
            }
        ]
        with mock.patch("quiz_manager.app.list_questions", return_value=(questions, 100)):
            response = self.client.get("/")

        page = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("100 câu", page)
        self.assertIn("Cấp", page)
        self.assertIn("Loại", page)
        self.assertIn("Câu hỏi", page)
        self.assertIn("Đáp án đúng", page)
        self.assertIn("She has lived here ___ 2015.", page)
        self.assertIn("since", page)

    def test_empty_database_shows_explicit_empty_state(self) -> None:
        with mock.patch("quiz_manager.app.list_questions", return_value=([], 0)):
            response = self.client.get("/")

        self.assertEqual(response.status_code, 200)
        self.assertIn("Chưa có câu hỏi nào.", response.get_data(as_text=True))

    def test_missing_database_config_shows_setup_guidance(self) -> None:
        with mock.patch(
            "quiz_manager.app.list_questions",
            side_effect=FileNotFoundError("missing database.json"),
        ):
            response = self.client.get("/")

        page = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 503)
        self.assertIn("data/database.example.json", page)
        self.assertIn("data/database.json", page)

    def test_mysql_or_missing_table_error_shows_recovery_command(self) -> None:
        with mock.patch(
            "quiz_manager.app.list_questions",
            side_effect=mysql.connector.Error("Table 'questions' doesn't exist"),
        ):
            response = self.client.get("/")

        page = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 503)
        self.assertIn("MySQL", page)
        self.assertIn("python -m quiz_manager.setup_database", page)

    def test_server_binds_only_to_loopback_on_port_5001(self) -> None:
        with mock.patch("quiz_manager.__main__.app.run") as run:
            main()

        run.assert_called_once_with(host="127.0.0.1", port=5001, debug=False)


class QuestionRepositoryTest(unittest.TestCase):
    def test_selects_correct_answer_text_and_total_count(self) -> None:
        connection = mock.Mock()
        cursor = mock.Mock()
        connection.cursor.return_value = cursor
        cursor.fetchall.return_value = [
            {
                "id": 1,
                "level": "B1",
                "topic": "GRAMMAR",
                "question": "She has lived here ___ 2015.",
                "answer_text": "since",
            }
        ]
        cursor.fetchone.return_value = {"total": 100}

        with mock.patch("quiz_manager.repository.connect", return_value=connection):
            questions, total = list_questions()

        self.assertEqual(total, 100)
        self.assertEqual(questions[0]["answer_text"], "since")
        statements = [call.args[0] for call in cursor.execute.call_args_list]
        self.assertIn("CASE answer", statements[0])
        self.assertIn("WHEN 4 THEN choice_4", statements[0])
        self.assertIn("SELECT COUNT(*) AS total", statements[1])
        cursor.close.assert_called_once()
        connection.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()
