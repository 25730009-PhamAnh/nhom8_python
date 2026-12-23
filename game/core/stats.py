"""Giữ con số mới nhất mà Game Manager gửi về: tim, điểm, cấp độ, điểm cao, lệnh hiện câu hỏi và kết quả thua.

HUD, màn hình bắt đầu và màn hình thua chỉ đọc số từ đây. Core không tự đặt ra hay tự đổi số nào.
Python thuần, không import pygame.
"""

import sys
from collections import deque

from game.events import Channel, EventBus
from game.events.definitions import (
    LEVELS,
    GameOver,
    HighScoreChanged,
    LevelChanged,
    LivesChanged,
    ScoreChanged,
    ShowQuiz,
)


def _is_int(value: object) -> bool:
    """`int` thật, không tính `bool` (trong Python `True` cũng là một `int`)."""
    return isinstance(value, int) and not isinstance(value, bool)


def _is_score(value: object) -> bool:
    """Điểm hợp lệ: `int` không âm."""
    return _is_int(value) and value >= 0


def _skip(event: object, reason: str) -> None:
    """In cảnh báo ra stderr, kèm dữ liệu đã nhận, khi bỏ một event."""
    print(f"Warning: {event!r} from Game Manager skipped: {reason}", file=sys.stderr)


class ManagerStats:
    """Nghe 6 event trên Channel.MANAGER và giữ số mới nhất của từng thứ.

    Số nào chưa nhận thì là None, và phần đó chưa vẽ.
    Handler chạy trên luồng của channel MANAGER, không phải vòng lặp game, nên chỉ ghi giá trị vào thuộc tính.
    Mỗi event ghi đúng một thuộc tính: tim ghi một cặp `(lives, max_lives)` để vòng lặp game không đọc lệch nhau.
    Dữ liệu sai thì bỏ event đó, in một dòng cảnh báo và giữ số cũ. Riêng GameOver mỗi lượt chỉ gửi một lần,
    bỏ đi thì lượt không bao giờ kết thúc, nên vẫn nhận và chỉ thay phần sai. ShowQuiz cũng vậy: bỏ đi thì
    game đứng yên chờ mãi.
    """

    def __init__(self, bus: EventBus) -> None:
        self.lives: tuple[int, int] | None = None  # (lives, max_lives)
        self.score: int | None = None
        self.level: str | None = None
        self.high_score: int | None = None
        # Kết quả thua đang chờ vòng lặp game xử lý. Luồng của bus thêm vào, vòng lặp game lấy ra:
        # deque làm hai việc này an toàn khi chạy ở hai luồng khác nhau
        self._game_over: deque[GameOver] = deque(maxlen=1)
        self._show_quiz: deque[ShowQuiz] = deque(maxlen=1)  # lệnh hiện câu hỏi đang chờ, giống _game_over
        # Đã nhận LivesChanged của lượt này chưa. Chưa thì GameOver nhận được là của lượt trước tới trễ
        self._lives_received = False
        bus.listen(Channel.MANAGER, self._on_lives_changed)
        bus.listen(Channel.MANAGER, self._on_score_changed)
        bus.listen(Channel.MANAGER, self._on_level_changed)
        bus.listen(Channel.MANAGER, self._on_high_score_changed)
        bus.listen(Channel.MANAGER, self._on_game_over)
        bus.listen(Channel.MANAGER, self._on_show_quiz)

    def take_game_over(self) -> GameOver | None:
        """Lấy kết quả thua đang chờ (nếu có) rồi xoá nó đi."""
        try:
            return self._game_over.popleft()
        except IndexError:
            return None

    def take_show_quiz(self) -> ShowQuiz | None:
        """Lấy lệnh hiện câu hỏi đang chờ (nếu có) rồi xoá nó đi. `death` là None nếu Manager gửi số sai."""
        try:
            return self._show_quiz.popleft()
        except IndexError:
            return None

    def start_run(self) -> None:
        """Quên số của lượt trước, trừ điểm cao. Phải gọi trước khi gửi RunStarted, để không xoá nhầm số mới."""
        self._lives_received = False
        self._game_over.clear()
        self._show_quiz.clear()
        self.lives = None
        self.score = None
        self.level = None

    def _on_lives_changed(self, event: LivesChanged) -> None:
        # Ghi cả khi dữ liệu sai: nếu không thì GameOver của lượt này cũng bị bỏ
        self._lives_received = True
        if not _is_int(event.lives) or not _is_int(event.max_lives):
            _skip(event, "lives and max_lives must be int")
        elif event.max_lives < 1:
            _skip(event, "max_lives must be at least 1")
        else:
            self.lives = (event.lives, event.max_lives)

    def _on_score_changed(self, event: ScoreChanged) -> None:
        if not _is_score(event.score):
            _skip(event, "score must be a non-negative int")
        else:
            self.score = event.score

    def _on_level_changed(self, event: LevelChanged) -> None:
        if event.level not in LEVELS:
            _skip(event, f"level must be one of {', '.join(LEVELS)}")
        else:
            self.level = event.level

    def _on_high_score_changed(self, event: HighScoreChanged) -> None:
        if not _is_score(event.high_score):
            _skip(event, "high_score must be a non-negative int")
        else:
            self.high_score = event.high_score

    def _on_game_over(self, event: GameOver) -> None:
        if not self._lives_received:
            _skip(event, "it arrived before this run's LivesChanged, so it belongs to an earlier run")
            return
        final_score, new_best = event.final_score, event.new_best
        if not _is_score(final_score) or not isinstance(new_best, bool):
            if not _is_score(final_score):
                final_score = self.score or 0
            if not isinstance(new_best, bool):
                new_best = False
            print(
                f"Warning: {event!r} from Game Manager has bad data (final_score must be a non-negative int, "
                f"new_best must be bool), using final_score={final_score}, new_best={new_best}",
                file=sys.stderr,
            )
        self._game_over.append(GameOver(final_score, new_best))

    def _on_show_quiz(self, event: ShowQuiz) -> None:
        if not _is_int(event.death) or event.death < 1:
            print(
                f"Warning: {event!r} from Game Manager has bad data (death must be an int of at least 1), "
                "showing the question without the death number",
                file=sys.stderr,
            )
            event = ShowQuiz(None)
        self._show_quiz.append(event)
