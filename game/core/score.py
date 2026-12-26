"""Điểm của lượt đang chơi: đếm theo quãng đường và báo cho Game Manager. Python thuần, không import pygame."""

from game.core import settings
from game.core.stats import ManagerStats
from game.events import Channel, EventBus
from game.events.definitions import ScoreChanged


class RunScore:
    """Đếm điểm của một lượt: chạy được `pixels_per_point` px (Game Manager gửi) thì thêm 1 điểm.

    Core giữ điểm để HUD tăng mượt, Manager chỉ cần biết khi qua mốc SCORE_REPORT_STEP (để lên cấp)
    và khi đụng chướng ngại vật (để có điểm cuối nếu người chơi thua).
    """

    def __init__(self, bus: EventBus, stats: ManagerStats) -> None:
        self._bus = bus
        self._stats = stats
        self.reset()

    @property
    def value(self) -> int:
        """Điểm hiện tại, là số nguyên không âm.

        Chưa nhận `pixels_per_point` (vài khung đầu của lượt đầu tiên) thì là 0.
        """
        pixels_per_point = self._stats.pixels_per_point
        return 0 if pixels_per_point is None else int(self._distance / pixels_per_point)

    def reset(self) -> None:
        """Lượt mới: về 0, không gửi event (Manager tự đặt lại khi nhận RunStarted)."""
        self._distance = 0.0  # px đã chạy trong lượt
        self._steps = 0  # số mốc SCORE_REPORT_STEP đã báo

    def add_distance(self, pixels: float) -> None:
        """Chạy thêm `pixels` px. Qua mốc mới thì báo một lần, kể cả khi một khung nhảy qua nhiều mốc."""
        self._distance += pixels
        steps = self.value // settings.SCORE_REPORT_STEP
        if steps > self._steps:
            self._steps = steps
            self.report()

    def report(self) -> None:
        """Gửi điểm hiện tại cho Game Manager."""
        self._bus.send(Channel.CORE, ScoreChanged(self.value))
