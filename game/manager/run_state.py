"""Luật của một lượt chơi: tim, số lần đụng, điểm, cấp độ, tốc độ. Không gửi event."""

from enum import Enum, auto

from game.events.definitions import LEVELS
from game.manager.config import GameConfig


def level_for(score: int, points_per_level: int) -> str:
    """Cấp độ theo điểm: cứ `points_per_level` điểm lên một cấp, tới C1 thì dừng."""
    level_index = max(score, 0) // points_per_level
    return LEVELS[min(level_index, len(LEVELS) - 1)]


def speed_for(score: int, config: GameConfig) -> float:
    """Tốc độ (px/giây) theo điểm: cứ `speed_step_points` điểm tăng một nấc, tới `max_speed` thì dừng."""
    speed_steps = max(score, 0) // config.speed_step_points
    return min(config.initial_speed + speed_steps * config.speed_step_increase, config.max_speed)


class RunPhase(Enum):
    """Trạng thái của lượt chơi.

    RUNNING ──hit──► ASKING ──resume──► RUNNING
                     ASKING ──lose_life, còn tim──► RUNNING
                     ASKING ──lose_life, hết tim──► OVER ──start──► RUNNING
    """

    RUNNING = auto()  # đang chạy
    ASKING = auto()  # đã đụng, đang chờ người chơi trả lời
    OVER = auto()  # đã thua, chờ lượt mới


class RunState:
    """Số và trạng thái (`phase`) của lượt đang chơi. Gọi sai thời điểm (ví dụ báo điểm khi đang hỏi) thì bỏ qua.

    `saved_best` là kỷ lục chốt lúc bắt đầu lượt, không đổi giữa lượt.
    """

    def __init__(self, config: GameConfig) -> None:
        self._config = config
        self.max_lives = config.lives
        self.start(0)

    def start(self, saved_best: int) -> None:
        """Bắt đầu lượt mới. Gọi lúc nào cũng được, vì người chơi có thể bỏ dở lượt bằng Esc."""
        self.phase = RunPhase.RUNNING
        self.lives = self.max_lives
        self.deaths = 0  # số lần đụng của lượt này
        self.score = 0
        self.saved_best = saved_best

    @property
    def level(self) -> str:
        return level_for(self.score, self._config.points_per_level)

    @property
    def speed(self) -> float:
        return speed_for(self.score, self._config)

    @property
    def new_best(self) -> bool:
        """True nếu điểm cao hơn kỷ lục lúc bắt đầu lượt."""
        return self.score > self.saved_best

    def set_score(self, score: object) -> None:
        """Ghi điểm Core vừa báo, chỉ khi đang chạy. Không phải `int` không âm thì ném ValueError."""
        if self.phase is not RunPhase.RUNNING:
            return
        if not isinstance(score, int) or isinstance(score, bool) or score < 0:
            raise ValueError(f"score must be a non-negative int, got {score!r}")
        self.score = score

    def hit(self) -> None:
        """Tăng số lần đụng rồi chuyển sang đang hỏi. Không trừ tim."""
        if self.phase is RunPhase.RUNNING:
            self.deaths += 1
            self.phase = RunPhase.ASKING

    def resume(self) -> None:
        """Trả lời đúng: quay lại đang chạy."""
        if self.phase is RunPhase.ASKING:
            self.phase = RunPhase.RUNNING

    def lose_life(self) -> bool:
        """Trả lời sai hoặc hết giờ: mất 1 tim, hết tim thì thua. Trả True nếu có trừ tim."""
        if self.phase is not RunPhase.ASKING:
            return False
        self.lives -= 1  # đang hỏi thì còn ít nhất 1 tim, nên không xuống dưới 0
        self.phase = RunPhase.RUNNING if self.lives > 0 else RunPhase.OVER
        return True
