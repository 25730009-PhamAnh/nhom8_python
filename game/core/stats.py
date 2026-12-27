"""Giữ thứ mới nhất mà Game Manager gửi về: tim, cấp độ, tốc độ, điểm cao, số px mỗi điểm, câu hỏi và kết quả thua.

Core không tự đặt ra hay tự đổi số nào ở đây. Điểm của lượt do Core đếm, nằm ở score.py.
Python thuần, không import pygame.
"""

import math
import sys
from collections import deque
from dataclasses import replace

from game.events import Channel, EventBus
from game.events.definitions import (
    LEVELS,
    GameOver,
    HighScoreChanged,
    LevelChanged,
    LivesChanged,
    NoQuestions,
    PixelsPerPointChanged,
    RunResumed,
    ShowQuiz,
    SpeedChanged,
)


def _is_int(value: object) -> bool:
    """`int` thật, không tính `bool` (trong Python `True` cũng là một `int`)."""
    return isinstance(value, int) and not isinstance(value, bool)


def _is_score(value: object) -> bool:
    """Điểm hợp lệ: `int` không âm."""
    return _is_int(value) and value >= 0


def _is_positive(value: object) -> bool:
    """`int` hoặc `float` lớn hơn 0; `bool`, NaN và Infinity không tính."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and 0 < value < math.inf


def _question_problem(event: ShowQuiz) -> str | None:
    """Trả lý do câu hỏi trong ShowQuiz không hiện được, hoặc None nếu dùng được."""
    if not all(isinstance(text, str) for text in (event.level, event.topic, event.text)):
        return "level, topic and text must be str"
    choices = event.choices
    if not isinstance(choices, tuple) or len(choices) != 4 or not all(isinstance(text, str) for text in choices):
        return "choices must be a tuple of 4 str"
    if not _is_int(event.answer) or not 0 <= event.answer < 4:
        return "answer must be an int from 0 to 3"
    if not _is_positive(event.answer_time):
        return "answer_time must be a positive number"
    return None


def _skip(event: object, reason: str) -> None:
    """In cảnh báo ra stderr, kèm dữ liệu đã nhận, khi bỏ một event."""
    print(f"Warning: {event!r} from Game Manager skipped: {reason}", file=sys.stderr)


class ManagerStats:
    """Nghe 9 event trên Channel.MANAGER và giữ số mới nhất của từng thứ.

    Số nào chưa nhận thì là None, và phần đó chưa vẽ.
    Handler chạy trên luồng của channel MANAGER, không phải vòng lặp game, nên chỉ ghi giá trị vào thuộc tính.
    Mỗi event ghi đúng một thuộc tính: tim ghi một cặp `(lives, max_lives)` để vòng lặp game không đọc lệch nhau.
    Dữ liệu sai thì bỏ event đó, in một dòng cảnh báo và giữ số cũ. Riêng GameOver mỗi lượt chỉ gửi một lần,
    bỏ đi thì lượt không bao giờ kết thúc, nên vẫn nhận và chỉ thay phần sai. ShowQuiz cũng vậy: bỏ đi thì
    game đứng yên chờ mãi, nên câu hỏi không hiện được thì coi như Quiz không có câu nào (`quiz_error`).
    """

    def __init__(self, bus: EventBus) -> None:
        self.lives: tuple[int, int] | None = None  # (lives, max_lives)
        self.level: str | None = None
        self.speed: float | None = None  # px/giây
        self.high_score: int | None = None
        self.pixels_per_point: float | None = None
        self.quiz_error = False  # True thì không có câu hỏi nào, không chơi được
        # Kết quả thua đang chờ vòng lặp game xử lý. Luồng của bus thêm vào, vòng lặp game lấy ra:
        # deque làm hai việc này an toàn khi chạy ở hai luồng khác nhau
        self._game_over: deque[GameOver] = deque(maxlen=1)
        self._show_quiz: deque[ShowQuiz] = deque(maxlen=1)  # câu hỏi đang chờ hiện, giống _game_over
        self._run_resumed: deque[RunResumed] = deque(maxlen=1)  # lệnh chạy tiếp sau khi trả lời sai, giống _game_over
        # Đã nhận LivesChanged của lượt này chưa. Chưa thì GameOver nhận được là của lượt trước tới trễ
        self._lives_received = False
        bus.listen(Channel.MANAGER, self._on_lives_changed)
        bus.listen(Channel.MANAGER, self._on_level_changed)
        bus.listen(Channel.MANAGER, self._on_speed_changed)
        bus.listen(Channel.MANAGER, self._on_high_score_changed)
        bus.listen(Channel.MANAGER, self._on_pixels_per_point_changed)
        bus.listen(Channel.MANAGER, self._on_game_over)
        bus.listen(Channel.MANAGER, self._on_show_quiz)
        bus.listen(Channel.MANAGER, self._on_no_questions)
        bus.listen(Channel.MANAGER, self._on_run_resumed)

    def take_game_over(self) -> GameOver | None:
        """Lấy kết quả thua đang chờ (nếu có) rồi xoá nó đi."""
        try:
            return self._game_over.popleft()
        except IndexError:
            return None

    def take_show_quiz(self) -> ShowQuiz | None:
        """Lấy câu hỏi đang chờ hiện (nếu có) rồi xoá nó đi. `death` là None nếu Manager gửi số sai."""
        try:
            return self._show_quiz.popleft()
        except IndexError:
            return None

    def take_run_resumed(self) -> bool:
        """True nếu có lệnh chạy tiếp đang chờ, rồi xoá nó đi."""
        try:
            self._run_resumed.popleft()
        except IndexError:
            return False
        return True

    def start_run(self) -> None:
        """Quên số của lượt trước, trừ điểm cao và số px mỗi điểm.

        Phải gọi trước khi gửi RunStarted, để không xoá nhầm số mới.
        """
        self._lives_received = False
        self._game_over.clear()
        self._show_quiz.clear()
        self._run_resumed.clear()
        self.lives = None
        self.level = None
        self.speed = None

    def _on_lives_changed(self, event: LivesChanged) -> None:
        # Ghi cả khi dữ liệu sai: nếu không thì GameOver của lượt này cũng bị bỏ
        self._lives_received = True
        if not _is_int(event.lives) or not _is_int(event.max_lives):
            _skip(event, "lives and max_lives must be int")
        elif event.max_lives < 1:
            _skip(event, "max_lives must be at least 1")
        else:
            self.lives = (event.lives, event.max_lives)

    def _on_level_changed(self, event: LevelChanged) -> None:
        if event.level not in LEVELS:
            _skip(event, f"level must be one of {', '.join(LEVELS)}")
        else:
            self.level = event.level

    def _on_speed_changed(self, event: SpeedChanged) -> None:
        if not _is_positive(event.speed):
            _skip(event, "speed must be a positive number")
        else:
            self.speed = event.speed

    def _on_pixels_per_point_changed(self, event: PixelsPerPointChanged) -> None:
        if not _is_positive(event.pixels_per_point):
            _skip(event, "pixels_per_point must be a positive number")
        else:
            self.pixels_per_point = event.pixels_per_point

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
                final_score = 0
            if not isinstance(new_best, bool):
                new_best = False
            print(
                f"Warning: {event!r} from Game Manager has bad data (final_score must be a non-negative int, "
                f"new_best must be bool), using final_score={final_score}, new_best={new_best}",
                file=sys.stderr,
            )
        self._game_over.append(GameOver(final_score, new_best))

    def _on_show_quiz(self, event: ShowQuiz) -> None:
        problem = _question_problem(event)
        if problem is not None:
            _skip(event, problem)
            self.quiz_error = True
            return
        if not _is_int(event.death) or event.death < 1:
            print(
                f"Warning: {event!r} from Game Manager has bad data (death must be an int of at least 1), "
                "showing the question without the death number",
                file=sys.stderr,
            )
            event = replace(event, death=None)
        self._show_quiz.append(event)

    def _on_no_questions(self, event: NoQuestions) -> None:
        self.quiz_error = True

    def _on_run_resumed(self, event: RunResumed) -> None:
        self._run_resumed.append(event)
