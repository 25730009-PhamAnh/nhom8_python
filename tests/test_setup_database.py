"""Kiểm thử việc khởi tạo database MySQL mà không cần server MySQL thật."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import mysql.connector

from quiz_manager.db import DatabaseConfig, load_db_config
from quiz_manager.setup_database import SEED_FILE, _load_seed_rows, main, setup_database


class FakeDatabase:
    def __init__(self) -> None:
        self.questions: list[tuple[object, ...]] = []
        self.executed_sql: list[str] = []
        self.insert_calls = 0

    def cursor(self):
        return FakeCursor(self)

    def commit(self) -> None:
        pass

    def rollback(self) -> None:
        pass

    def close(self) -> None:
        pass


class FakeCursor:
    def __init__(self, database: FakeDatabase) -> None:
        self.database = database
        self._count = 0

    def execute(self, sql: str) -> None:
        self.database.executed_sql.append(sql)
        if sql.startswith("SELECT COUNT(*)"):
            self._count = len(self.database.questions)

    def fetchone(self) -> tuple[int]:
        return (self._count,)

    def executemany(self, sql: str, rows: list[tuple[object, ...]]) -> None:
        self.database.insert_calls += 1
        self.database.questions.extend(rows)

    def close(self) -> None:
        pass


class LoadDatabaseConfigTest(unittest.TestCase):
    def test_missing_config_explains_how_to_create_it(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "database.json"
            with self.assertRaisesRegex(FileNotFoundError, "database.example.json"):
                load_db_config(path)

    def test_invalid_port_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "database.json"
            path.write_text(
                json.dumps({"user": "root", "port": True}),
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "Cổng MySQL không hợp lệ"):
                load_db_config(path)


class SetupDatabaseTest(unittest.TestCase):
    def test_seed_with_wrong_level_type_reports_invalid_data(self) -> None:
        question = {
            "level": [],
            "topic": "GRAMMAR",
            "question": "Question?",
            "choices": ["one", "two", "three", "four"],
            "answer": 1,
        }
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "questions.json"
            path.write_text(json.dumps([question]), encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "cấp độ hoặc loại không hợp lệ"):
                _load_seed_rows(path)

    def test_first_run_seeds_100_questions_and_second_run_keeps_them(self) -> None:
        database = FakeDatabase()
        config = DatabaseConfig("127.0.0.1", 3306, "root", "", "english_dash")
        output = io.StringIO()
        with (
            mock.patch("quiz_manager.setup_database.load_db_config", return_value=config),
            mock.patch("quiz_manager.setup_database.connect", return_value=database),
            contextlib.redirect_stdout(output),
        ):
            first_count = setup_database(SEED_FILE)
            second_count = setup_database(SEED_FILE)

        self.assertEqual(first_count, 100)
        self.assertEqual(second_count, 100)
        self.assertEqual(len(database.questions), 100)
        self.assertEqual(database.insert_calls, 1)
        self.assertIn("CREATE TABLE IF NOT EXISTS questions", " ".join(database.executed_sql))
        self.assertEqual(output.getvalue().count("có 100 câu hỏi"), 2)

    def test_mysql_error_is_printed_with_recovery_guidance(self) -> None:
        output = io.StringIO()
        with (
            mock.patch(
                "quiz_manager.setup_database.setup_database",
                side_effect=mysql.connector.Error("Access denied"),
            ),
            contextlib.redirect_stderr(output),
        ):
            exit_code = main()

        self.assertEqual(exit_code, 1)
        self.assertIn("MySQL", output.getvalue())
        self.assertIn("đảm bảo MySQL đang chạy", output.getvalue())


if __name__ == "__main__":
    unittest.main()
