"""Luật của một lần hỏi: đang ở bước nào, còn mấy giây, đã chọn ô nào. Phần vẽ ở quiz_panel.py."""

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
    """Giữ câu hỏi đang hiện và đồng hồ, gửi RightAnswer / WrongAnswer lên Channel.CORE."""

    def __init__(self, bus: EventBus, on_answered: Callable[[bool], None]) -> None:
        """`on_answered(is_correct)` được gọi một lần cho mỗi câu, để Game phát tiếng đúng hoặc sai."""
        self._bus = bus
        self._on_answered = on_answered
        self.start()

    def start(self) -> None:
        """Vừa đụng chướng ngại vật: chưa có câu hỏi, chờ Game Manager."""
        self.question: ShowQuiz | None = None
        self.chosen_index: int | None = None  # ô người chơi đã chọn (đếm từ 0), None khi chưa chọn hoặc hết giờ
        self.time_left = 0.0
        self._enter_phase(QuizPhase.WAITING)

    def ask(self, question: ShowQuiz) -> None:
        """Hiện một câu hỏi mới, đồng hồ chạy lại từ đầu."""
        self.question = question
        self.chosen_index = None
        self.time_left = question.answer_time
        self._enter_phase(QuizPhase.ANSWERING)

    def choose(self, choice_index: int) -> None:
        """Người chơi chọn ô `choice_index` (đếm từ 0). Mỗi câu chỉ tính lần chọn đầu."""
        if self.phase is not QuizPhase.ANSWERING:
            return
        self.chosen_index = choice_index
        self._finish(is_correct=choice_index == self.question.answer)

    def update(self, delta_time: float) -> bool:
        """Cho đồng hồ chạy `delta_time` giây. Trả True đúng một lần, lúc vừa hiện xong kết quả đúng."""
        self.phase_time += delta_time
        if self.phase is QuizPhase.ANSWERING:
            self.time_left = max(self.time_left - delta_time, 0.0)
            if self.time_left == 0.0:
                self._finish(is_correct=False)  # hết giờ tính là sai
        elif self.phase is QuizPhase.RIGHT and self.phase_time >= settings.CORRECT_SHOW_TIME:
            self._enter_phase(QuizPhase.WAITING)
            return True
        elif self.phase is QuizPhase.WRONG and self.phase_time >= settings.WRONG_SHOW_TIME:
            self._enter_phase(QuizPhase.WAITING)
        return False

    def _finish(self, is_correct: bool) -> None:
        """Báo kết quả ngay, không đợi hiện xong, để Game Manager trừ tim ngay lúc sai."""
        self._enter_phase(QuizPhase.RIGHT if is_correct else QuizPhase.WRONG)
        self._bus.send(Channel.CORE, RightAnswer() if is_correct else WrongAnswer())
        self._on_answered(is_correct)

    def _enter_phase(self, phase: QuizPhase) -> None:
        self.phase = phase
        self.phase_time = 0.0  # số giây đã ở bước hiện tại
