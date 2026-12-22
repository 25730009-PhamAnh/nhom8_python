"""Game Manager GIẢ, chỉ để Core có số mà vẽ HUD và hai màn hình trước khi có Manager thật.

#15 ghép Game Manager thật thì xoá file này (và dòng tạo nó trong main.py).

Python thuần: chỉ import game.events, không import pygame hay file nào khác của Core.
Mọi con số đều cố định, lấy theo hình phác ở spec luật chơi mục 2.
"""

from game.events import Channel, EventBus
from game.events.definitions import (
    HighScoreChanged,
    LevelChanged,
    LivesChanged,
    OutOfLives,
    PlayerHitObstacle,
    RunStarted,
    ScoreChanged,
)

MAX_LIVES = 3
SCORE = 840
LEVEL = "B1"
HIGH_SCORE = 1250


class FakeGameManager:
    """Gửi điểm cao ngay khi được tạo, gửi đủ số mỗi khi bắt đầu lượt, trừ tim mỗi lần đụng.

    Phải tạo sau Game: bus bỏ event nếu lúc gửi chưa có ai nghe.
    Hai handler cùng nằm trên Channel.CORE nên chạy trên cùng một luồng, không cần khoá.
    """

    def __init__(self, bus: EventBus) -> None:
        self._bus = bus
        self._lives = MAX_LIVES
        bus.listen(Channel.CORE, self._on_run_started)
        bus.listen(Channel.CORE, self._on_player_hit)
        bus.send(Channel.MANAGER, HighScoreChanged(HIGH_SCORE))

    def _on_run_started(self, event: RunStarted) -> None:
        """Lượt mới: đặt tim về tối đa rồi gửi đủ bốn số."""
        self._lives = MAX_LIVES
        self._bus.send(Channel.MANAGER, LivesChanged(self._lives, MAX_LIVES))
        self._bus.send(Channel.MANAGER, ScoreChanged(SCORE))
        self._bus.send(Channel.MANAGER, LevelChanged(LEVEL))
        self._bus.send(Channel.MANAGER, HighScoreChanged(HIGH_SCORE))

    def _on_player_hit(self, event: PlayerHitObstacle) -> None:
        """Tạm tới Core 5: mỗi lần đụng mất 1 tim, hết tim thì báo thua.

        Hết tim rồi mà vẫn nhận PlayerHitObstacle (cảnh còn chạy vài ms trước khi Core chuyển màn hình) thì bỏ qua.
        """
        if self._lives == 0:
            return
        self._lives -= 1
        self._bus.send(Channel.MANAGER, LivesChanged(self._lives, MAX_LIVES))
        if self._lives == 0:
            self._bus.send(Channel.MANAGER, OutOfLives(final_score=SCORE, new_best=False))
