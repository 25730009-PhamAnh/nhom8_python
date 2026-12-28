"""Một lần hỏi, từ lúc đụng chướng ngại vật tới lúc trả lời xong: đang ở bước nào, còn mấy giây, đã chọn ô nào.

Chỉ có luật, không vẽ (phần vẽ ở quiz_panel.py). Python thuần, không import pygame.
"""

from collections.abc import Callable
from enum import Enum, auto

from game.core import settings
from game.events import Channel, EventBus
from game.events.definitions import RightAnswer, ShowQuiz, WrongAnswer


class QuizPhase(Enum):
    """Các bước của một lần hỏi."""

    WAITING = auto()  # chờ Game Manager quyết định: hỏi, chạy tiếp hay thua
    ANSWERING = auto()  # đang hiện câu hỏi, đồng hồ đang chạy
    RIGHT = auto()  # đang hiện kết quả đúng
    WRONG = auto()  # đang hiện kết quả sai (hoặc hết giờ)


class QuizRound:
    """Giữ câu hỏi đang hiện và các đồng hồ, gửi RightAnswer / WrongAnswer lên Channel.CORE.

    `question` là event ShowQuiz của Game Manager: câu hỏi, đáp án đúng, thời gian trả lời và số N của "Death #N".
    Thời gian cộng dồn theo `dt` của vòng lặp game.
    """

    def __init__(self, bus: EventBus, on_answered: Callable[[bool], None]) -> None:
        """`on_answered(right)` được gọi ngay trong vòng lặp game, mỗi câu một lần, để Game phát tiếng đúng hoặc sai."""
        self._bus = bus
        self._on_answered = on_answered
        self.start()

    def start(self) -> None:
        """Vừa đụng chướng ngại vật: chưa có câu hỏi, chờ Game Manager."""
        self.question: ShowQuiz | None = None
        self.chosen: int | None = None  # ô người chơi đã chọn (đếm từ 0), None khi chưa chọn hoặc hết giờ
        self.time_left = 0.0
        self._enter(QuizPhase.WAITING)

    def ask(self, question: ShowQuiz) -> None:
        """Hiện một câu hỏi mới, đồng hồ chạy lại từ đầu."""
        self.question = question
        self.chosen = None
        self.time_left = question.answer_time
        self._enter(QuizPhase.ANSWERING)

    def choose(self, index: int) -> None:
        """Người chơi chọn ô `index` (đếm từ 0). Chỉ có tác dụng khi đang trả lời, nên mỗi câu chỉ tính lần chọn đầu."""
        if self.phase is not QuizPhase.ANSWERING:
            return
        self.chosen = index
        self._finish(right=index == self.question.answer)

    def update(self, dt: float) -> bool:
        """Cho đồng hồ chạy `dt` giây. Trả True đúng một lần, lúc vừa hiện xong kết quả đúng."""
        self.phase_time += dt
        if self.phase is QuizPhase.ANSWERING:
            self.time_left = max(self.time_left - dt, 0.0)
            if self.time_left == 0.0:
                self._finish(right=False)  # hết giờ tính là sai
        elif self.phase is QuizPhase.RIGHT and self.phase_time >= settings.CORRECT_SHOW_TIME:
            self._enter(QuizPhase.WAITING)
            return True
        elif self.phase is QuizPhase.WRONG and self.phase_time >= settings.WRONG_SHOW_TIME:
            self._enter(QuizPhase.WAITING)
        return False

    def _finish(self, right: bool) -> None:
        """Báo kết quả ngay, không đợi hiện xong, để Game Manager trừ tim ngay lúc sai."""
        self._enter(QuizPhase.RIGHT if right else QuizPhase.WRONG)
        self._bus.send(Channel.CORE, RightAnswer() if right else WrongAnswer())
        self._on_answered(right)

    def _enter(self, phase: QuizPhase) -> None:
        self.phase = phase
        self.phase_time = 0.0  # số giây đã ở bước hiện tại
