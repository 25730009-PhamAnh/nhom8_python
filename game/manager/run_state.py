"""Số và trạng thái của một lượt chơi: tim, số lần đụng, điểm, cấp độ, tốc độ và kỷ lục (logic thuần, không gửi event).

File này là Python thuần, không dùng pygame và không import Core (quy tắc ở game/events/definitions.py).
GameManager đọc các số ở đây rồi gửi event; RunState không biết gì về bus.
Điểm do Core đếm và báo qua ScoreChanged; RunState chỉ ghi lại để tính cấp độ, tốc độ và so với kỷ lục.
"""

from enum import Enum, auto

from game.events.definitions import LEVELS
from game.manager.config import GameConfig


def level_for(score: int, points_per_level: int) -> str:
    """Cấp độ theo điểm: cứ `points_per_level` điểm lên một cấp, tới C1 thì dừng.

    Với 1000 điểm mỗi cấp: 0–999 là A1, 1000–1999 là A2, ..., từ 4000 trở lên là C1.
    Điểm âm được coi là 0, nên kết quả luôn nằm trong LEVELS.
    """
    index = max(score, 0) // points_per_level
    return LEVELS[min(index, len(LEVELS) - 1)]


def speed_for(score: int, config: GameConfig) -> float:
    """Tốc độ (px/giây) theo điểm: cứ `speed_step_points` điểm tăng `speed_step_increase`, tới `max_speed` thì dừng.

    Với config mặc định: 0–99 điểm là 360, 100–199 là 372, ..., từ 6000 điểm trở lên là 1080.
    Điểm âm được coi là 0.
    """
    steps = max(score, 0) // config.speed_step_points
    return min(config.initial_speed + steps * config.speed_step_increase, config.max_speed)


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
    """Giữ số và trạng thái (`phase`) của lượt đang chơi. Mọi con số lấy từ game config, không viết cứng.

    Luật (spec mục 5, 6, 7, 9):
    - Va chạm chỉ tăng số lần đụng (`hit`), không trừ tim.
    - Trả lời sai hoặc hết giờ mới mất 1 tim (`lose_life`); còn tim thì chạy tiếp, hết tim là thua.
    - Cấp độ và tốc độ tính từ điểm Core báo (`set_score`).
    - `saved_best` là kỷ lục đã lưu, chốt lúc bắt đầu lượt, và cũng là số BEST trong suốt lượt
      (giữa lượt BEST không đổi). `new_best` so điểm cuối với kỷ lục đó.
    - Gọi sai thời điểm (ví dụ báo điểm khi đang hỏi) thì bỏ qua, không số nào đổi.
      Riêng `start` lúc nào cũng được, vì người chơi có thể bỏ dở lượt bằng Esc.
    """

    def __init__(self, config: GameConfig) -> None:
        self._config = config
        self.max_lives = config.lives  # GameConfig đã kiểm tra là int > 0
        self.start(0)

    def start(self, saved_best: int) -> None:
        """Bắt đầu lượt mới: tim đầy, chưa đụng lần nào, điểm 0, nhớ kỷ lục đã lưu."""
        self.phase = RunPhase.RUNNING
        self.lives = self.max_lives
        self.deaths = 0  # số lần đụng của lượt này, Core hiện là "Death #N"
        self.score = 0
        self.saved_best = saved_best

    @property
    def level(self) -> str:
        """Cấp độ tính thẳng từ điểm, nên không bao giờ lệch với điểm."""
        return level_for(self.score, self._config.points_per_level)

    @property
    def speed(self) -> float:
        """Tốc độ (px/giây) tính thẳng từ điểm, nên lượt mới tự về tốc độ đầu."""
        return speed_for(self.score, self._config)

    @property
    def new_best(self) -> bool:
        """True nếu điểm lượt này cao hơn kỷ lục đã lưu lúc bắt đầu lượt."""
        return self.score > self.saved_best

    def set_score(self, score: object) -> None:
        """Ghi điểm Core vừa báo; cấp độ và tốc độ đổi theo.

        Chỉ nhận khi đang chạy: từ lúc đụng tới lúc trả lời, và sau khi thua, điểm đứng yên.
        Điểm phải là `int` không âm (`bool` không tính); sai thì ném ValueError và giữ điểm cũ.
        """
        if self.phase is not RunPhase.RUNNING:
            return
        if not isinstance(score, int) or isinstance(score, bool) or score < 0:
            raise ValueError(f"score must be a non-negative int, got {score!r}")
        self.score = score

    def hit(self) -> None:
        """Nhân vật đụng chướng ngại vật: tăng số lần đụng rồi chuyển sang đang hỏi. Không trừ tim."""
        if self.phase is RunPhase.RUNNING:
            self.deaths += 1
            self.phase = RunPhase.ASKING

    def resume(self) -> None:
        """Trả lời đúng: quay lại đang chạy."""
        if self.phase is RunPhase.ASKING:
            self.phase = RunPhase.RUNNING

    def lose_life(self) -> bool:
        """Trả lời sai hoặc hết giờ: mất 1 tim rồi chạy tiếp, hết tim thì đã thua. Trả True nếu có trừ tim."""
        if self.phase is not RunPhase.ASKING:
            return False
        self.lives -= 1  # đang hỏi thì còn ít nhất 1 tim, nên không xuống dưới 0
        self.phase = RunPhase.RUNNING if self.lives > 0 else RunPhase.OVER
        return True
