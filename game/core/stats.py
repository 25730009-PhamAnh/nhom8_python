"""Thứ mới nhất Game Manager gửi về: tim, cấp độ, tốc độ, điểm cao, câu hỏi, kết quả thua..."""

import math
import sys
from collections import deque
from dataclasses import replace

from game.events import Channel, EventBus
from game.events.definitions import (
    GameOver,
    HighScoreChanged,
    LevelChanged,
    LevelListChanged,
    LivesChanged,
    NoQuestions,
    PixelsPerPointChanged,
    RunResumed,
    ShowQuiz,
    SpeedChanged,
)


def _is_int(value: object) -> bool:
    """`int` thật, không tính `bool`."""
    return isinstance(value, int) and not isinstance(value, bool)


def _is_score(value: object) -> bool:
    """Điểm hợp lệ: `int` không âm."""
    return _is_int(value) and value >= 0


def _is_positive(value: object) -> bool:
    """Số lớn hơn 0; `bool`, NaN và Infinity không tính."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and 0 < value < math.inf


def _question_problem(event: ShowQuiz) -> str | None:
    """Lý do câu hỏi không hiện được, hoặc None nếu dùng được."""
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


def _warn_skipped(event: object, reason: str) -> None:
    """In cảnh báo khi bỏ một event."""
    print(f"Warning: {event!r} from Game Manager skipped: {reason}", file=sys.stderr)


class ManagerStats:
    """Nghe Channel.MANAGER và giữ số mới nhất của từng thứ, chưa nhận thì là None.

    Handler chạy trên luồng của channel, không phải vòng lặp game, nên chỉ ghi giá trị vào thuộc tính.
    Dữ liệu sai thì in cảnh báo và giữ số cũ. Riêng GameOver sai vẫn nhận và chỉ thay phần sai, ShowQuiz sai thì
    coi như Quiz không có câu nào: bỏ hẳn hai event này là game đứng yên mãi.
    """

    def __init__(self, bus: EventBus) -> None:
        self.lives: tuple[int, int] | None = None  # (lives, max_lives)
        self.levels: tuple[str, ...] = ()  # các cấp chọn được, từ dễ tới khó
        self.level: str | None = None  # cấp của lượt đang chơi
        self.speed: float | None = None  # px/giây
        self.high_scores: dict[str, int] = {}  # điểm cao theo cấp
        self.pixels_per_point: float | None = None
        self.quiz_error = False  # True thì không có câu hỏi nào, không chơi được
        # Đang chờ vòng lặp game xử lý. Luồng của bus thêm vào, vòng lặp game lấy ra: deque an toàn cho việc này
        self._game_over: deque[GameOver] = deque(maxlen=1)
        self._show_quiz: deque[ShowQuiz] = deque(maxlen=1)
        self._run_resumed: deque[RunResumed] = deque(maxlen=1)
        # Chưa nhận LivesChanged của lượt này thì GameOver vừa tới là của lượt trước
        self._lives_received = False
        bus.listen(Channel.MANAGER, self._on_lives_changed)
        bus.listen(Channel.MANAGER, self._on_level_list_changed)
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
        """Quên số của lượt trước, trừ danh sách cấp, điểm cao và số px mỗi điểm. Phải gọi trước khi gửi RunStarted."""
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
            _warn_skipped(event, "lives and max_lives must be int")
        elif event.max_lives < 1:
            _warn_skipped(event, "max_lives must be at least 1")
        else:
            self.lives = (event.lives, event.max_lives)

    def _on_level_list_changed(self, event: LevelListChanged) -> None:
        levels = event.levels
        if not isinstance(levels, tuple) or not levels or not all(isinstance(level, str) for level in levels):
            _warn_skipped(event, "levels must be a non-empty tuple of str")
        else:
            self.levels = levels

    def _on_level_changed(self, event: LevelChanged) -> None:
        if not isinstance(event.level, str):
            _warn_skipped(event, "level must be str")
        else:
            self.level = event.level

    def _on_speed_changed(self, event: SpeedChanged) -> None:
        if not _is_positive(event.speed):
            _warn_skipped(event, "speed must be a positive number")
        else:
            self.speed = event.speed

    def _on_pixels_per_point_changed(self, event: PixelsPerPointChanged) -> None:
        if not _is_positive(event.pixels_per_point):
            _warn_skipped(event, "pixels_per_point must be a positive number")
        else:
            self.pixels_per_point = event.pixels_per_point

    def _on_high_score_changed(self, event: HighScoreChanged) -> None:
        if not isinstance(event.level, str):
            _warn_skipped(event, "level must be str")
        elif not _is_score(event.high_score):
            _warn_skipped(event, "high_score must be a non-negative int")
        else:
            self.high_scores[event.level] = event.high_score

    def _on_game_over(self, event: GameOver) -> None:
        if not self._lives_received:
            _warn_skipped(event, "it arrived before this run's LivesChanged, so it belongs to an earlier run")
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
            _warn_skipped(event, problem)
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
