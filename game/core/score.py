"""Điểm của lượt đang chơi: đếm theo quãng đường và báo cho Game Manager."""

from game.core import settings
from game.core.stats import ManagerStats
from game.events import Channel, EventBus
from game.events.definitions import ScoreChanged


class RunScore:
    """Đếm điểm của một lượt: cứ `pixels_per_point` px (Game Manager gửi) được 1 điểm."""

    def __init__(self, bus: EventBus, stats: ManagerStats) -> None:
        self._bus = bus
        self._stats = stats
        self.reset()

    @property
    def value(self) -> int:
        """Điểm hiện tại; chưa nhận `pixels_per_point` thì là 0."""
        pixels_per_point = self._stats.pixels_per_point
        return 0 if pixels_per_point is None else int(self._distance / pixels_per_point)

    def reset(self) -> None:
        """Lượt mới: về 0, không gửi event."""
        self._distance = 0.0  # px đã chạy trong lượt
        self._reported_steps = 0  # đã báo bao nhiêu mốc SCORE_REPORT_STEP

    def add_distance(self, pixels: float) -> None:
        """Chạy thêm `pixels` px; qua mốc mới thì báo Game Manager một lần."""
        self._distance += pixels
        reached_steps = self.value // settings.SCORE_REPORT_STEP
        if reached_steps > self._reported_steps:
            self._reported_steps = reached_steps
            self.report()

    def report(self) -> None:
        """Gửi điểm hiện tại cho Game Manager."""
        self._bus.send(Channel.CORE, ScoreChanged(self.value))
