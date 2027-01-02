"""Unit test cho Game Core. Chạy ở thư mục gốc: `python -m unittest -v`."""

import unittest

import pygame

from game.core.game import Game
from game.core.screens import visible_levels
from game.events.definitions import LevelListChanged, RunStarted
from tests.fake_bus import FakeBus


class ChooseLevelTest(unittest.TestCase):
    def setUp(self) -> None:
        self.bus = FakeBus()
        self.game = Game(self.bus)
        self.addCleanup(pygame.quit)

    def press(self, *keys: int) -> None:
        for key in keys:
            self.game._handle_key(key)

    def receive_levels(self, *levels: str) -> None:
        """Game Manager gửi danh sách cấp, rồi game chạy qua một khung."""
        self.bus.deliver(LevelListChanged(levels))
        self.game.update(0)

    def test_arrows_choose_the_level_of_the_run(self) -> None:
        self.receive_levels("A1", "B1", "C2")
        self.press(pygame.K_LEFT)  # đã ở A1 thì đứng yên
        self.assertEqual(self.game.selected_level, "A1")
        self.press(*[pygame.K_RIGHT] * 4)  # tới C2 thì dừng
        self.assertEqual(self.game.selected_level, "C2")
        self.press(pygame.K_LEFT, pygame.K_SPACE)
        self.assertEqual(self.bus.sent, [RunStarted("B1")])

    def test_keys_do_nothing_until_the_levels_arrive(self) -> None:
        self.press(pygame.K_RIGHT, pygame.K_SPACE)
        self.game.draw()
        self.assertEqual(self.bus.sent, [])

    def test_selected_level_is_kept_when_a_level_is_added(self) -> None:
        self.receive_levels("A1", "C1")
        self.press(pygame.K_RIGHT)
        self.receive_levels("A1", "B1", "C1", "C2")
        self.assertEqual(self.game.selected_level, "C1")

    def test_first_level_is_selected_when_the_selected_one_is_gone(self) -> None:
        self.receive_levels("A1", "C1")
        self.press(pygame.K_RIGHT)
        self.receive_levels("A1", "B1")
        self.assertEqual(self.game.selected_level, "A1")

    def test_level_of_the_run_stays_until_the_start_screen(self) -> None:
        self.receive_levels("A1", "C1")
        self.press(pygame.K_RIGHT, pygame.K_SPACE)
        self.receive_levels("A1")  # C1 bị xoá trong lúc đang chơi
        self.assertEqual(self.game.selected_level, "C1")
        self.press(pygame.K_ESCAPE)
        self.game.update(0)
        self.assertEqual(self.game.selected_level, "A1")


class VisibleLevelsTest(unittest.TestCase):
    """Hàng chọn cấp chỉ đủ chỗ cho một số cấp nên phải cuộn theo cấp đang chọn."""

    def test_short_list_is_shown_whole(self) -> None:
        self.assertEqual(visible_levels(("A1", "A2"), "A2", 3), ("A1", "A2"))

    def test_long_list_scrolls_with_the_selected_level(self) -> None:
        levels = ("A1", "A2", "B1", "B2", "C1")
        for selected, expected in (
            ("A1", ("A1", "A2", "B1")),
            ("B1", ("A2", "B1", "B2")),
            ("C1", ("B1", "B2", "C1")),
        ):
            with self.subTest(selected=selected):
                self.assertEqual(visible_levels(levels, selected, 3), expected)
