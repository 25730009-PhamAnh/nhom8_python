"""Kiểm thử trang danh sách Quiz Manager bằng Flask test client."""

import unittest
from unittest import mock

import mysql.connector

from quiz_manager.app import app
from quiz_manager.__main__ import main
from quiz_manager.repository import (
    DuplicateQuestionError,
    create_question,
    list_questions,
)
from quiz_manager.validator import validate_question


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

    def test_new_question_form_is_available_from_the_list(self) -> None:
        with mock.patch("quiz_manager.app.list_questions", return_value=([], 0)):
            page = self.client.get("/").get_data(as_text=True)
        response = self.client.get("/questions/new")

        self.assertIn("Thêm câu hỏi", page)
        self.assertEqual(response.status_code, 200)
        self.assertIn('name="choice_4"', response.get_data(as_text=True))

    def test_invalid_submission_keeps_values_and_shows_field_errors(self) -> None:
        form_data = {
            "level": "B1",
            "topic": "GRAMMAR",
            "question": "Question from the form",
            "choice_1": "same",
            "choice_2": "same",
            "choice_3": "third",
            "choice_4": "fourth",
            "answer": "1",
        }
        with mock.patch("quiz_manager.app.create_question") as create:
            response = self.client.post("/questions/new", data=form_data)

        page = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 400)
        self.assertIn('value="Question from the form"', page)
        self.assertIn("4 đáp án phải khác nhau.", page)
        create.assert_not_called()

    def test_duplicate_question_returns_to_form_without_losing_text(self) -> None:
        form_data = {
            "level": "B1",
            "topic": "GRAMMAR",
            "question": "Question already in the database",
            "choice_1": "one",
            "choice_2": "two",
            "choice_3": "three",
            "choice_4": "four",
            "answer": "2",
        }
        with mock.patch(
            "quiz_manager.app.create_question",
            side_effect=DuplicateQuestionError("Câu hỏi này đã tồn tại trong database."),
        ):
            response = self.client.post("/questions/new", data=form_data)

        page = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 400)
        self.assertIn("Question already in the database", page)
        self.assertIn("đã tồn tại", page)

    def test_valid_submission_saves_cleaned_question_and_redirects(self) -> None:
        form_data = {
            "level": " b1 ",
            "topic": " grammar ",
            "question": " New question ",
            "choice_1": " one ",
            "choice_2": " two ",
            "choice_3": " three ",
            "choice_4": " four ",
            "answer": "3",
        }
        with mock.patch("quiz_manager.app.create_question") as create:
            response = self.client.post("/questions/new", data=form_data)

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, "/")
        create.assert_called_once_with(
            {
                "level": "B1",
                "topic": "GRAMMAR",
                "question": "New question",
                "choices": ("one", "two", "three", "four"),
                "answer": 3,
            }
        )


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

    def test_create_question_uses_parameters_and_commits(self) -> None:
        question, errors = validate_question(
            {
                "level": "B1",
                "topic": "GRAMMAR",
                "question": "New question",
                "choice_1": "one",
                "choice_2": "two",
                "choice_3": "three",
                "choice_4": "four",
                "answer": "3",
            }
        )
        self.assertEqual(errors, {})
        self.assertIsNotNone(question)

        connection = mock.Mock()
        cursor = mock.Mock()
        cursor.lastrowid = 41
        connection.cursor.return_value = cursor
        with mock.patch("quiz_manager.repository.connect", return_value=connection):
            question_id = create_question(question)

        sql, params = cursor.execute.call_args.args
        self.assertIn("VALUES (%s, %s, %s, %s, %s, %s, %s, %s)", sql)
        self.assertEqual(
            params,
            ("B1", "GRAMMAR", "New question", "one", "two", "three", "four", 3),
        )
        self.assertEqual(question_id, 41)
        connection.commit.assert_called_once()
        cursor.close.assert_called_once()
        connection.close.assert_called_once()

    def test_duplicate_integrity_error_is_reported_as_duplicate_question(self) -> None:
        question, errors = validate_question(
            {
                "level": "B1",
                "topic": "GRAMMAR",
                "question": "Duplicate question",
                "choice_1": "one",
                "choice_2": "two",
                "choice_3": "three",
                "choice_4": "four",
                "answer": "1",
            }
        )
        self.assertEqual(errors, {})
        self.assertIsNotNone(question)

        connection = mock.Mock()
        cursor = mock.Mock()
        cursor.execute.side_effect = mysql.connector.IntegrityError(
            errno=1062,
            msg="duplicate key",
        )
        connection.cursor.return_value = cursor
        with (
            mock.patch("quiz_manager.repository.connect", return_value=connection),
            self.assertRaises(DuplicateQuestionError),
        ):
            create_question(question)

        connection.rollback.assert_called_once()
        connection.commit.assert_not_called()


if __name__ == "__main__":
    unittest.main()
