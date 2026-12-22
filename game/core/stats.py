"""Giữ con số mới nhất mà Game Manager gửi về: tim, điểm, cấp độ, điểm cao và kết quả thua.

HUD, màn hình bắt đầu và màn hình thua chỉ đọc số từ đây. Core không tự đặt ra hay tự đổi số nào.
Python thuần, không import pygame.
"""

import sys
from collections import deque

from game.events import Channel, EventBus
from game.events.definitions import HighScoreChanged, LevelChanged, LivesChanged, OutOfLives, ScoreChanged


def _is_int(value: object) -> bool:
    """`int` thật, không tính `bool` (trong Python `True` cũng là một `int`)."""
    return isinstance(value, int) and not isinstance(value, bool)


def _skip(event: object, reason: str) -> None:
    """In cảnh báo ra stderr khi bỏ một event có dữ liệu sai."""
    print(f"Warning: {type(event).__name__} from Game Manager skipped: {reason}", file=sys.stderr)


class ManagerStats:
    """Nghe 5 event trên Channel.MANAGER và giữ số mới nhất của từng thứ.

    Số nào chưa nhận thì là None, và phần đó chưa vẽ.
    Handler chạy trên luồng của channel MANAGER, không phải vòng lặp game, nên chỉ ghi giá trị vào thuộc tính.
    Mỗi event ghi đúng một thuộc tính: tim ghi một cặp `(lives, max_lives)` để vòng lặp game không đọc lệch nhau.
    Dữ liệu sai kiểu thì bỏ event đó, in một dòng cảnh báo và giữ số cũ.
    """

    def __init__(self, bus: EventBus) -> None:
        self.lives: tuple[int, int] | None = None  # (lives, max_lives)
        self.score: int | None = None
        self.level: str | None = None
        self.high_score: int | None = None
        # Kết quả thua đang chờ vòng lặp game xử lý. Luồng của bus thêm vào, vòng lặp game lấy ra:
        # deque làm hai việc này an toàn khi chạy ở hai luồng khác nhau
        self._out_of_lives: deque[OutOfLives] = deque(maxlen=1)
        bus.listen(Channel.MANAGER, self._on_lives_changed)
        bus.listen(Channel.MANAGER, self._on_score_changed)
        bus.listen(Channel.MANAGER, self._on_level_changed)
        bus.listen(Channel.MANAGER, self._on_high_score_changed)
        bus.listen(Channel.MANAGER, self._on_out_of_lives)

    def take_out_of_lives(self) -> OutOfLives | None:
        """Lấy kết quả thua đang chờ (nếu có) rồi xoá nó đi."""
        try:
            return self._out_of_lives.popleft()
        except IndexError:
            return None

    def clear_out_of_lives(self) -> None:
        """Bỏ kết quả thua còn giữ từ trước (gọi lúc bắt đầu lượt mới)."""
        self._out_of_lives.clear()

    def _on_lives_changed(self, event: LivesChanged) -> None:
        if not _is_int(event.lives) or not _is_int(event.max_lives):
            _skip(event, "lives and max_lives must be int")
        elif event.max_lives < 1:
            _skip(event, "max_lives must be at least 1")
        else:
            self.lives = (event.lives, event.max_lives)

    def _on_score_changed(self, event: ScoreChanged) -> None:
        if not _is_int(event.score):
            _skip(event, "score must be int")
        else:
            self.score = event.score

    def _on_level_changed(self, event: LevelChanged) -> None:
        if not isinstance(event.level, str):
            _skip(event, "level must be str")
        else:
            self.level = event.level

    def _on_high_score_changed(self, event: HighScoreChanged) -> None:
        if not _is_int(event.high_score):
            _skip(event, "high_score must be int")
        else:
            self.high_score = event.high_score

    def _on_out_of_lives(self, event: OutOfLives) -> None:
        if not _is_int(event.final_score) or not isinstance(event.new_best, bool):
            _skip(event, "final_score must be int and new_best must be bool")
        else:
            self._out_of_lives.append(event)
