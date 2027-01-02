"""Unit test cho các pattern chướng ngại vật. Chạy ở thư mục gốc: `python -m unittest -v`."""

import unittest

from game.core.obstacle_data import check_pattern, load_obstacle_data
from game.events.definitions import Pattern, PatternItem
from game.manager.config import load_config
from game.manager.pattern_bank import load_patterns
from tests.dodge_checker import DodgeChecker


class PatternFileTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.checker = DodgeChecker()

    def test_checker_tells_possible_from_impossible(self) -> None:
        def cactus_row(*positions: int) -> Pattern:
            return Pattern("", tuple(PatternItem("cactus", x) for x in positions))

        self.assertTrue(self.checker.can_dodge(cactus_row(0, 400), 360))
        # Né được, nhưng không dư 0,05 giây cho người bấm lệch
        self.assertFalse(self.checker.can_dodge(cactus_row(0, 130), 360))
        # Dài hơn một cú nhảy
        self.assertFalse(self.checker.can_dodge(cactus_row(*range(0, 480, 48)), 360))

    def test_every_pattern_can_be_dodged_at_every_speed(self) -> None:
        config = load_config()
        speed_gap = (config.max_speed - config.initial_speed) / 4
        speeds = [config.initial_speed + step * speed_gap for step in range(5)]  # từ đầu lượt tới tối đa
        catalog = load_obstacle_data()
        for pattern in load_patterns():
            # Như Core: sắp chướng ngại vật theo vị trí; id hoặc độ cao sai thì ném ValueError
            pattern = check_pattern(pattern, catalog)
            for speed in speeds:
                with self.subTest(pattern=pattern.name, speed=speed):
                    self.assertTrue(self.checker.can_dodge(pattern, speed))
