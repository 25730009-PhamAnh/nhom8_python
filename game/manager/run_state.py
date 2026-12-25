"""Số của một lượt chơi: tim, số lần đụng, điểm, cấp độ và kỷ lục (logic thuần, không gửi event).

File này là Python thuần, không dùng pygame và không import Core (quy tắc ở game/events/definitions.py).
GameManager đọc các số ở đây rồi gửi event; RunState không biết gì về bus.
Điểm do Core đếm và báo qua ScoreChanged; RunState chỉ ghi lại để tính cấp độ và so với kỷ lục.
"""

from game.events.definitions import LEVELS
from game.manager.config import GameConfig


def level_for(score: int, points_per_level: int) -> str:
    """Cấp độ theo điểm: cứ `points_per_level` điểm lên một cấp, tới C1 thì dừng.

    Với 500 điểm mỗi cấp: 0–499 là A1, 500–999 là A2, ..., từ 2000 trở lên là C1.
    Điểm âm được coi là 0, nên kết quả luôn nằm trong LEVELS.
    """
    index = max(score, 0) // points_per_level
    return LEVELS[min(index, len(LEVELS) - 1)]


class RunState:
    """Giữ số của lượt đang chơi. Mọi con số lấy từ game config, không viết cứng.

    Luật (spec mục 5, 6, 7, 9):
    - Va chạm chỉ tăng số lần đụng (`hit`), không trừ tim.
    - Trả lời sai hoặc hết giờ mới mất 1 tim (`lose_life`); hết tim là thua.
    - Cấp độ tính từ điểm Core báo (`set_score`).
    - `saved_best` là kỷ lục đã lưu, chốt lúc bắt đầu lượt, và cũng là số BEST trong suốt lượt
      (giữa lượt BEST không đổi). `new_best` so điểm cuối với kỷ lục đó.
    """

    def __init__(self, config: GameConfig) -> None:
        self._config = config
        self.max_lives = config.lives  # GameConfig đã kiểm tra là int > 0
        self.start(0)

    def start(self, saved_best: int) -> None:
        """Bắt đầu lượt mới: tim đầy, chưa đụng lần nào, điểm 0, nhớ kỷ lục đã lưu."""
        self.lives = self.max_lives
        self.deaths = 0  # số lần đụng của lượt này, Core hiện là "Death #N"
        self.score = 0
        self.saved_best = saved_best

    @property
    def level(self) -> str:
        """Cấp độ tính thẳng từ điểm, nên không bao giờ lệch với điểm."""
        return level_for(self.score, self._config.points_per_level)

    @property
    def new_best(self) -> bool:
        """True nếu điểm lượt này cao hơn kỷ lục đã lưu lúc bắt đầu lượt."""
        return self.score > self.saved_best

    @property
    def out_of_lives(self) -> bool:
        """True khi hết tim, tức là thua."""
        return self.lives == 0

    def set_score(self, score: object) -> bool:
        """Ghi điểm Core vừa báo. Trả True nếu vì thế mà cấp độ đổi.

        Điểm phải là `int` không âm (`bool` không tính); sai thì ném ValueError và giữ điểm cũ.
        """
        if not isinstance(score, int) or isinstance(score, bool) or score < 0:
            raise ValueError(f"score must be a non-negative int, got {score!r}")
        old_level = self.level
        self.score = score
        return self.level != old_level

    def hit(self) -> int:
        """Nhân vật đụng chướng ngại vật: tăng số lần đụng rồi trả về số đó. Không trừ tim."""
        self.deaths += 1
        return self.deaths

    def lose_life(self) -> None:
        """Trả lời sai hoặc hết giờ: mất 1 tim, không xuống dưới 0."""
        self.lives = max(self.lives - 1, 0)
