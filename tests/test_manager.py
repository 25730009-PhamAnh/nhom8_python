"""Unit test cho Game Manager. Chạy ở thư mục gốc: `python -m unittest -v`."""

import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from game.events.definitions import (
    GameOver,
    HighScoreChanged,
    LevelListChanged,
    PlayerHit,
    RunStarted,
    ScoreChanged,
    WrongAnswer,
)
from game.manager import GameManager
from game.manager.config import GameConfig
from game.manager.pattern_bank import PatternBank
from game.manager.run_state import RunState
from game.manager.score_store import ScoreStore
from game.quiz import Question
from tests.fake_bus import FakeBus


class RunStateTest(unittest.TestCase):
    def test_level_stays_the_same_while_speed_grows(self) -> None:
        run = RunState(GameConfig())
        run.start("B1", 0)
        run.set_score(5000)
        self.assertEqual((run.level, run.speed), ("B1", 960.0))


class PatternBankTest(unittest.TestCase):
    def test_higher_scores_bring_harder_patterns(self) -> None:
        rows = [
            {"name": "easy", "obstacles": [["rock", 0]]},  # không ghi min_score là dùng từ đầu lượt
            {"name": "hard 1", "min_score": 500, "rest": 300, "obstacles": [["rock", 0], ["bee", 150, "low"]]},
            {"name": "hard 2", "min_score": 500, "obstacles": [["rock", 0], ["bee", 150, "head"]]},
        ]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "patterns.json"
            path.write_text(json.dumps(rows), encoding="utf-8")
            bank = PatternBank(path)
        picked = {score: {bank.pick(score).name for _ in range(20)} for score in (0, 499, 500, 9000)}
        hard = {"hard 1", "hard 2"}
        self.assertEqual(picked, {0: {"easy"}, 499: {"easy"}, 500: hard, 9000: hard})


class LevelsAndHighScoresTest(unittest.TestCase):
    def setUp(self) -> None:
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "highscore.json"

    def start_manager(self) -> FakeBus:
        """Tạo Game Manager lưu điểm cao vào thư mục tạm và không cần Quiz Manager."""
        self.quiz = quiz = mock.Mock(is_empty=False, levels=("A1", "B1", "C2"))
        quiz.get_question.return_value = Question("B1", "GRAMMAR", "q", ("a", "b", "c", "d"), 0)
        config = GameConfig(high_score_file=str(self.path))
        bus = FakeBus()
        with (
            mock.patch("game.manager.game_manager.load_config", return_value=config),
            mock.patch("game.manager.game_manager.QuizBank", return_value=quiz),
        ):
            GameManager(bus)
        return bus

    def test_core_gets_every_level_with_its_best_when_the_game_opens(self) -> None:
        ScoreStore(self.path).save({"C2": 700})
        self.assertEqual(
            self.start_manager().sent,
            [
                HighScoreChanged("A1", 0),
                HighScoreChanged("B1", 0),
                HighScoreChanged("C2", 700),
                LevelListChanged(("A1", "B1", "C2")),
            ],
        )

    def test_a_new_run_sends_the_levels_just_read_from_quiz_manager(self) -> None:
        bus = self.start_manager()
        self.quiz.new_round.side_effect = lambda: setattr(self.quiz, "levels", ("A1", "D1"))
        bus.sent.clear()
        bus.deliver(RunStarted("A1"))
        self.assertEqual(
            bus.sent[-3:], [HighScoreChanged("A1", 0), HighScoreChanged("D1", 0), LevelListChanged(("A1", "D1"))]
        )

    def test_best_belongs_to_the_level_of_the_run(self) -> None:
        bus = self.start_manager()

        def lose_run(level: str, score: int) -> None:
            bus.deliver(RunStarted(level))
            bus.deliver(ScoreChanged(score))
            for _ in range(GameConfig().lives):
                bus.deliver(PlayerHit())
                bus.deliver(WrongAnswer())

        lose_run("A1", 700)
        bus.deliver(RunStarted("A1"))  # lượt này bỏ dở bằng Esc
        bus.deliver(ScoreChanged(900))
        lose_run("C2", 300)
        self.assertEqual(bus.sent[-1], GameOver(300, new_best=True))
        self.assertEqual(ScoreStore(self.path).load(), {"A1": 700, "C2": 300})

    def test_best_of_a_level_missing_from_the_list_is_kept(self) -> None:
        ScoreStore(self.path).save({"B2": 500})  # B2 không có trong danh sách, ví dụ vừa bị xoá
        bus = self.start_manager()
        bus.deliver(RunStarted("A1"))
        bus.deliver(ScoreChanged(100))
        for _ in range(GameConfig().lives):
            bus.deliver(PlayerHit())
            bus.deliver(WrongAnswer())
        self.assertEqual(ScoreStore(self.path).load(), {"B2": 500, "A1": 100})

    def test_old_or_bad_files_keep_the_good_levels(self) -> None:
        for content, expected in (
            ({"high_score": 1250}, {}),  # file kiểu cũ, một điểm chung cho mọi cấp
            ({"high_scores": {"A1": "x", "B1": 300}}, {"B1": 300}),
            ({"high_scores": []}, {}),
        ):
            with self.subTest(content=content), contextlib.redirect_stderr(io.StringIO()):
                self.path.write_text(json.dumps(content), encoding="utf-8")
                self.assertEqual(ScoreStore(self.path).load(), expected)
