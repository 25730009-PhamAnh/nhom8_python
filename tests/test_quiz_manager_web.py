"""Kiểm thử trang danh sách Quiz Manager bằng Flask test client."""

import unittest
from unittest import mock

import mysql.connector

from quiz_manager.app import app
from quiz_manager.__main__ import main
from quiz_manager.repository import (
    DuplicateQuestionError,
    create_question,
    delete_question,
    get_question,
    list_questions,
    update_question,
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

    def test_filter_values_are_applied_and_preserved_with_clear_action(self) -> None:
        question = {
            "id": 8,
            "level": "B1",
            "topic": "GRAMMAR",
            "question": "Find ___ here",
            "answer_text": "one",
        }
        with mock.patch(
            "quiz_manager.app.list_questions",
            return_value=([question], 12),
        ) as list_filtered:
            response = self.client.get("/?q=___&level=B1&topic=GRAMMAR")

        page = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("12 câu", page)
        self.assertIn('value="___"', page)
        self.assertIn('<option value="B1" selected>', page)
        self.assertIn('<option value="GRAMMAR" selected>', page)
        self.assertIn('href="/"', page)
        self.assertIn("Bỏ lọc", page)
        list_filtered.assert_called_once_with(keyword="___", level="B1", topic="GRAMMAR")

    def test_empty_filtered_results_are_explained(self) -> None:
        with mock.patch("quiz_manager.app.list_questions", return_value=([], 0)):
            response = self.client.get("/?q=missing")

        self.assertIn(
            "Không có câu hỏi nào khớp với điều kiện lọc.",
            response.get_data(as_text=True),
        )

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

    def test_list_has_edit_link_and_post_delete_confirmation(self) -> None:
        question = {
            "id": 17,
            "level": "B1",
            "topic": "GRAMMAR",
            "question": "Question?",
            "answer_text": "one",
        }
        with mock.patch("quiz_manager.app.list_questions", return_value=([question], 1)):
            page = self.client.get("/").get_data(as_text=True)

        self.assertIn('href="/questions/17/edit"', page)
        self.assertIn('method="post"', page)
        self.assertIn('action="/questions/17/delete"', page)
        self.assertIn("confirm(", page)

    def test_edit_get_prefills_existing_question(self) -> None:
        existing = {
            "id": 17,
            "level": "B1",
            "topic": "GRAMMAR",
            "question": "Existing question?",
            "choice_1": "one",
            "choice_2": "two",
            "choice_3": "three",
            "choice_4": "four",
            "answer": 3,
        }
        with (
            mock.patch("quiz_manager.app.get_question", return_value=existing),
            mock.patch("quiz_manager.app.update_question") as update,
        ):
            response = self.client.get("/questions/17/edit")

        page = response.get_data(as_text=True)
        self.assertEqual(response.status_code, 200)
        self.assertIn("Sửa câu hỏi", page)
        self.assertIn('value="Existing question?"', page)
        self.assertIn('value="three"', page)
        self.assertRegex(page, r'name="answer" value="3"\s+checked')
        update.assert_not_called()

    def test_editing_same_question_is_saved_without_duplicate_error(self) -> None:
        existing = {
            "id": 17,
            "level": "B1",
            "topic": "GRAMMAR",
            "question": "Existing question?",
            "choice_1": "one",
            "choice_2": "two",
            "choice_3": "three",
            "choice_4": "four",
            "answer": 3,
        }
        form_data = {
            "level": "B1",
            "topic": "GRAMMAR",
            "question": "Existing question?",
            "choice_1": "one",
            "choice_2": "two",
            "choice_3": "three",
            "choice_4": "four",
            "answer": "3",
        }
        with (
            mock.patch("quiz_manager.app.get_question", return_value=existing),
            mock.patch("quiz_manager.app.update_question", return_value=True) as update,
        ):
            response = self.client.post("/questions/17/edit", data=form_data)

        self.assertEqual(response.status_code, 302)
        update.assert_called_once()
        self.assertEqual(update.call_args.args[0], 17)
        self.assertEqual(update.call_args.args[1]["question"], "Existing question?")

    def test_editing_question_deleted_in_another_tab_shows_not_found(self) -> None:
        existing = {
            "id": 17,
            "level": "B1",
            "topic": "GRAMMAR",
            "question": "Existing question?",
            "choice_1": "one",
            "choice_2": "two",
            "choice_3": "three",
            "choice_4": "four",
            "answer": 3,
        }
        with (
            mock.patch("quiz_manager.app.get_question", return_value=existing),
            mock.patch("quiz_manager.app.update_question", return_value=False),
        ):
            response = self.client.post(
                "/questions/17/edit",
                data={
                    "level": "B1",
                    "topic": "GRAMMAR",
                    "question": "Existing question?",
                    "choice_1": "one",
                    "choice_2": "two",
                    "choice_3": "three",
                    "choice_4": "four",
                    "answer": "3",
                },
            )

        self.assertEqual(response.status_code, 404)
        self.assertIn("Không còn câu này.", response.get_data(as_text=True))

    def test_edit_missing_question_shows_not_found(self) -> None:
        with mock.patch("quiz_manager.app.get_question", return_value=None):
            response = self.client.get("/questions/17/edit")

        self.assertEqual(response.status_code, 404)
        self.assertIn("Không còn câu này.", response.get_data(as_text=True))

    def test_delete_is_post_only_and_missing_question_is_reported(self) -> None:
        with mock.patch("quiz_manager.app.delete_question", return_value=False) as delete:
            get_response = self.client.get("/questions/17/delete")
            post_response = self.client.post("/questions/17/delete")

        self.assertEqual(get_response.status_code, 405)
        self.assertEqual(post_response.status_code, 404)
        self.assertIn("Không còn câu này.", post_response.get_data(as_text=True))
        delete.assert_called_once_with(17)

    def test_delete_success_redirects_to_updated_list(self) -> None:
        with mock.patch("quiz_manager.app.delete_question", return_value=True) as delete:
            response = self.client.post("/questions/17/delete")

        self.assertEqual(response.status_code, 302)
        self.assertEqual(response.location, "/")
        delete.assert_called_once_with(17)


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

    def test_combined_filters_use_parameters_and_treat_wildcards_literally(self) -> None:
        connection = mock.Mock()
        cursor = mock.Mock()
        cursor.fetchall.return_value = []
        cursor.fetchone.return_value = {"total": 0}
        connection.cursor.return_value = cursor
        with mock.patch("quiz_manager.repository.connect", return_value=connection):
            questions, total = list_questions(keyword="_%", level="B1", topic="GRAMMAR")

        self.assertEqual(questions, [])
        self.assertEqual(total, 0)
        list_sql, list_params = cursor.execute.call_args_list[0].args
        count_sql, count_params = cursor.execute.call_args_list[1].args
        self.assertIn("level = %s AND topic = %s", list_sql)
        self.assertIn("LOCATE(LOWER(%s), LOWER(question)) > 0", list_sql)
        self.assertIn("LOWER(question)", list_sql)
        self.assertEqual(list_params, ["B1", "GRAMMAR", "_%"])
        self.assertIn("LOCATE", count_sql)
        self.assertEqual(count_params, list_params)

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

    def test_get_question_uses_parameterized_id(self) -> None:
        connection = mock.Mock()
        cursor = mock.Mock()
        cursor.fetchone.return_value = {"id": 17, "question": "Question?"}
        connection.cursor.return_value = cursor
        with mock.patch("quiz_manager.repository.connect", return_value=connection):
            question = get_question(17)

        self.assertEqual(question["id"], 17)
        sql, params = cursor.execute.call_args.args
        self.assertIn("WHERE id = %s", sql)
        self.assertEqual(params, (17,))
        cursor.close.assert_called_once()
        connection.close.assert_called_once()

    def test_update_question_commits_unchanged_existing_row(self) -> None:
        question, errors = validate_question(
            {
                "level": "B1",
                "topic": "GRAMMAR",
                "question": "Same question",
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
        cursor.rowcount = 0
        cursor.fetchone.return_value = {"id": 17}
        connection.cursor.return_value = cursor
        with mock.patch("quiz_manager.repository.connect", return_value=connection):
            updated = update_question(17, question)

        self.assertTrue(updated)
        update_sql, update_params = cursor.execute.call_args_list[0].args
        self.assertIn("UPDATE questions", update_sql)
        self.assertIn("WHERE id = %s", update_sql)
        self.assertEqual(update_params[-1], 17)
        self.assertEqual(cursor.execute.call_args_list[1].args, ("SELECT id FROM questions WHERE id = %s", (17,)))
        connection.commit.assert_called_once()

    def test_update_missing_row_returns_false_and_delete_uses_id_parameter(self) -> None:
        question, errors = validate_question(
            {
                "level": "B1",
                "topic": "GRAMMAR",
                "question": "Question",
                "choice_1": "one",
                "choice_2": "two",
                "choice_3": "three",
                "choice_4": "four",
                "answer": "1",
            }
        )
        self.assertEqual(errors, {})
        self.assertIsNotNone(question)

        update_connection = mock.Mock()
        update_cursor = mock.Mock()
        update_cursor.rowcount = 0
        update_cursor.fetchone.return_value = None
        update_connection.cursor.return_value = update_cursor
        with mock.patch("quiz_manager.repository.connect", return_value=update_connection):
            self.assertFalse(update_question(17, question))

        delete_connection = mock.Mock()
        delete_cursor = mock.Mock()
        delete_cursor.rowcount = 0
        delete_connection.cursor.return_value = delete_cursor
        with mock.patch("quiz_manager.repository.connect", return_value=delete_connection):
            self.assertFalse(delete_question(17))

        self.assertEqual(delete_cursor.execute.call_args.args, ("DELETE FROM questions WHERE id = %s", (17,)))
        delete_connection.commit.assert_called_once()


if __name__ == "__main__":
    unittest.main()
