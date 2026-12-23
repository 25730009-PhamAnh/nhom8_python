"""Game Manager GIẢ, chỉ để Core có số mà vẽ HUD và hai màn hình trước khi có Manager thật.

#15 ghép Game Manager thật thì xoá file này (và dòng tạo nó trong main.py).

Python thuần: chỉ import game.events, không import pygame hay file nào khác của Core.
Mọi con số đều cố định, lấy theo hình phác ở spec luật chơi mục 2.
"""

from game.events import Channel, EventBus
from game.events.definitions import (
    GameOver,
    HighScoreChanged,
    LevelChanged,
    LivesChanged,
    PlayerHit,
    RunStarted,
    ScoreChanged,
    ShowQuiz,
    WrongAnswer,
)

MAX_LIVES = 3
SCORE = 840
LEVEL = "B1"
HIGH_SCORE = 1250


class FakeGameManager:
    """Gửi điểm cao ngay khi được tạo, gửi đủ số mỗi khi bắt đầu lượt, đếm lần đụng và trừ tim khi trả lời sai.

    Phải tạo sau Game: bus bỏ event nếu lúc gửi chưa có ai nghe.
    Các handler cùng nằm trên Channel.CORE nên chạy trên cùng một luồng, không cần khoá.
    Không nghe RightAnswer vì chưa có gì để làm; Manager thật có thể dùng, ví dụ để thống kê.
    """

    def __init__(self, bus: EventBus) -> None:
        self._bus = bus
        self._lives = MAX_LIVES
        self._deaths = 0  # số lần đụng của lượt này, hiện là "Death #N"
        bus.listen(Channel.CORE, self._on_run_started)
        bus.listen(Channel.CORE, self._on_player_hit)
        bus.listen(Channel.CORE, self._on_wrong_answer)
        bus.send(Channel.MANAGER, HighScoreChanged(HIGH_SCORE))

    def _on_run_started(self, event: RunStarted) -> None:
        """Lượt mới: đặt tim về tối đa, đếm lại lần đụng rồi gửi đủ bốn số."""
        self._lives = MAX_LIVES
        self._deaths = 0
        self._bus.send(Channel.MANAGER, LivesChanged(self._lives, MAX_LIVES))
        self._bus.send(Channel.MANAGER, ScoreChanged(SCORE))
        self._bus.send(Channel.MANAGER, LevelChanged(LEVEL))
        self._bus.send(Channel.MANAGER, HighScoreChanged(HIGH_SCORE))

    def _on_player_hit(self, event: PlayerHit) -> None:
        """Đụng chướng ngại vật: đếm thêm một lần, không trừ tim."""
        self._deaths += 1
        self._ask_or_end()

    def _on_wrong_answer(self, event: WrongAnswer) -> None:
        """Trả lời sai hoặc hết giờ: trừ một tim. Hết tim rồi mà vẫn nhận thì bỏ qua."""
        if self._lives == 0:
            return
        self._lives -= 1
        self._bus.send(Channel.MANAGER, LivesChanged(self._lives, MAX_LIVES))
        self._ask_or_end()

    def _ask_or_end(self) -> None:
        """Còn tim thì cho hỏi một câu, hết tim thì báo thua."""
        if self._lives > 0:
            self._bus.send(Channel.MANAGER, ShowQuiz(self._deaths))
        else:
            self._bus.send(Channel.MANAGER, GameOver(final_score=SCORE, new_best=False))
