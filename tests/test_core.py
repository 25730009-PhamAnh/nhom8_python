"""Unit test cho Game Core. Chạy ở thư mục gốc: `python -m unittest -v`."""

import unittest

import pygame

from game.core.game import Game
from game.events.definitions import RunStarted
from tests.fake_bus import FakeBus


class ChooseLevelTest(unittest.TestCase):
    def setUp(self) -> None:
        self.bus = FakeBus()
        self.game = Game(self.bus)
        self.addCleanup(pygame.quit)

    def press(self, *keys: int) -> None:
        for key in keys:
            self.game._handle_key(key)

    def test_arrows_choose_the_level_of_the_run(self) -> None:
        self.press(pygame.K_LEFT)  # đã ở A1 thì đứng yên
        self.assertEqual(self.game.selected_level, "A1")
        self.press(*[pygame.K_RIGHT] * 6)  # tới C1 thì dừng
        self.assertEqual(self.game.selected_level, "C1")
        self.press(pygame.K_LEFT, pygame.K_SPACE)
        self.assertEqual(self.bus.sent, [RunStarted("B2")])
