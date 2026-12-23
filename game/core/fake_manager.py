"""Game Manager GIẢ, làm tạm những việc Manager thật (game/manager/) chưa làm, để Core chơi được trọn một lượt.

main.py chạy cả hai cùng lúc. Hiện Manager thật chỉ trả lời PatternRequested, còn lại nằm ở đây.

Bốn handler ở đây dùng chung tim, điểm, cấp độ và kỷ lục, nên đừng bỏ lẻ từng cái: bỏ mỗi _on_run_started
thì tim không được đặt lại, từ lượt thứ hai đụng một lần là thua. Giữ nguyên file này tới khi Manager thật
làm đủ RunStarted, ScoreChanged, PlayerHit và WrongAnswer, rồi xoá cả file và dòng tạo nó trong main.py.
Trong lúc cả hai cùng trả lời một event thì số của bản giả được dùng, vì nó được tạo sau nên gửi sau.

Python thuần: chỉ import game.events, không import pygame hay file nào khác của Core.
"""

from game.events import Channel, EventBus
from game.events.definitions import (
    LEVELS,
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
POINTS_PER_LEVEL = 500
HIGH_SCORE = 300  # kỷ lục lúc mở game; để thấp cho dễ thử "NEW BEST!"


class FakeGameManager:
    """Tính cấp độ theo điểm Core báo, đếm lần đụng, trừ tim khi trả lời sai và giữ kỷ lục lúc game đang mở.

    Phải tạo sau Game: điểm cao được gửi ngay ở đây, mà bus bỏ event nếu lúc gửi chưa có ai nghe.
    Các handler cùng nằm trên Channel.CORE nên chạy trên cùng một luồng, không cần khoá.
    Không nghe RightAnswer vì chưa có gì để làm; Manager thật có thể dùng, ví dụ để thống kê.
    """

    def __init__(self, bus: EventBus) -> None:
        self._bus = bus
        self._high_score = HIGH_SCORE
        self._reset_run()
        bus.listen(Channel.CORE, self._on_run_started)
        bus.listen(Channel.CORE, self._on_score_changed)
        bus.listen(Channel.CORE, self._on_player_hit)
        bus.listen(Channel.CORE, self._on_wrong_answer)
        bus.send(Channel.MANAGER, HighScoreChanged(self._high_score))

    def _reset_run(self) -> None:
        """Số của một lượt mới: tim đầy, chưa đụng lần nào, điểm 0, cấp thấp nhất."""
        self._lives = MAX_LIVES
        self._deaths = 0  # số lần đụng của lượt này, hiện là "Death #N"
        self._score = 0  # điểm Core báo gần nhất
        self._level = LEVELS[0]

    def _on_run_started(self, event: RunStarted) -> None:
        """Lượt mới: đặt lại số rồi gửi đủ ba số. Điểm do Core tự đếm nên không gửi."""
        self._reset_run()
        self._bus.send(Channel.MANAGER, LivesChanged(self._lives, MAX_LIVES))
        self._bus.send(Channel.MANAGER, LevelChanged(self._level))
        self._bus.send(Channel.MANAGER, HighScoreChanged(self._high_score))

    def _on_score_changed(self, event: ScoreChanged) -> None:
        """Nhớ điểm; cứ POINTS_PER_LEVEL điểm thì lên một cấp, tới cấp cuối thì dừng."""
        self._score = event.score
        level = LEVELS[min(event.score // POINTS_PER_LEVEL, len(LEVELS) - 1)]
        if level != self._level:
            self._level = level
            self._bus.send(Channel.MANAGER, LevelChanged(level))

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
        """Còn tim thì cho hỏi một câu, hết tim thì so điểm với kỷ lục rồi báo thua.

        Core báo điểm ngay trước PlayerHit và điểm đứng yên từ đó, nên `_score` là đúng điểm cuối.
        """
        if self._lives > 0:
            self._bus.send(Channel.MANAGER, ShowQuiz(self._deaths))
            return
        new_best = self._score > self._high_score
        if new_best:
            self._high_score = self._score
            self._bus.send(Channel.MANAGER, HighScoreChanged(self._high_score))
        self._bus.send(Channel.MANAGER, GameOver(self._score, new_best))
