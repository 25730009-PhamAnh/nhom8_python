"""Game Manager: nghe event của Core trên bus rồi gửi kết quả lại."""

import sys
from collections.abc import Callable

from game.events import Channel, EventBus
from game.events.definitions import (
    GameOver,
    HighScoreChanged,
    LevelChanged,
    LivesChanged,
    NoQuestions,
    PatternRequested,
    PatternsAdded,
    PixelsPerPointChanged,
    PlayerHit,
    RightAnswer,
    RunResumed,
    RunStarted,
    ScoreChanged,
    ShowQuiz,
    SpeedChanged,
    WrongAnswer,
)
from game.manager.config import load_config
from game.manager.pattern_bank import PatternBank
from game.manager.run_state import RunPhase, RunState
from game.manager.score_store import ScoreStore
from game.quiz import QuizBank


def _warn(message: str) -> None:
    print(f"Warning: {message}", file=sys.stderr)


class GameManager:
    """Nghe `Channel.CORE` và trả lời lên `Channel.MANAGER`. Ý nghĩa từng event: game/events/definitions.py.

    Phải tạo sau Game: Manager gửi `HighScoreChanged` ngay trong constructor, mà bus bỏ event khi chưa có ai nghe.
    """

    def __init__(self, bus: EventBus) -> None:
        self._bus = bus
        self._config = load_config()
        self._score_store = ScoreStore(self._config.high_score_path)
        self._high_score = self._score_store.load()
        self._run = RunState(self._config)
        self._run.start(self._high_score)
        # Gửi GameOver rồi thì event tới muộn chỉ được nhắc lại kết quả, không ghi file lần nữa
        self._game_over_sent = False
        self._pattern_bank = PatternBank()
        self._quiz = QuizBank(self._config.quiz_server_url)
        # Mọi handler nghe cùng một channel nên chạy lần lượt trên một luồng, không cần khoá dữ liệu
        bus.listen(Channel.CORE, self._on_pattern_requested)
        bus.listen(Channel.CORE, self._on_run_started)
        bus.listen(Channel.CORE, self._on_score_changed)
        bus.listen(Channel.CORE, self._on_player_hit)
        bus.listen(Channel.CORE, self._on_wrong_answer)
        bus.listen(Channel.CORE, self._on_right_answer)
        self._send(HighScoreChanged(self._high_score))
        if self._quiz.is_empty:
            self._send(NoQuestions())

    def _send(self, event: object) -> None:
        self._bus.send(Channel.MANAGER, event)

    def _on_pattern_requested(self, event: PatternRequested) -> None:
        """Mỗi lần xin chỉ gửi một pattern, để cấp độ mới có hiệu lực từ pattern kế tiếp."""
        self._send(PatternsAdded((self._pattern_bank.pick(self._run.level),)))

    def _on_run_started(self, event: RunStarted) -> None:
        """Đặt lại số của lượt mới rồi gửi cho Core. Điểm do Core tự đếm nên không gửi."""
        try:
            run = self._run
            run.start(self._high_score)
            self._game_over_sent = False
            self._send(LivesChanged(run.lives, run.max_lives))
            self._send(LevelChanged(run.level))
            self._send(SpeedChanged(run.speed))
            self._send(HighScoreChanged(run.saved_best))
            self._send(PixelsPerPointChanged(self._config.pixels_per_point))
            self._quiz.new_round()  # sau cùng: Quiz có lỗi thì Core vẫn đã nhận đủ số của lượt mới
        except Exception as error:
            # Bus cũng bắt lỗi, nhưng tự báo ở đây cho rõ event nào hỏng
            _warn(f"Game Manager could not start the run: {type(error).__name__}: {error}")

    def _on_score_changed(self, event: ScoreChanged) -> None:
        """Ghi điểm, rồi báo cấp độ và tốc độ nếu vừa đổi. Điểm sai thì in cảnh báo và giữ điểm cũ."""
        try:
            run = self._run
            old_level, old_speed = run.level, run.speed
            run.set_score(event.score)
            if run.level != old_level:
                self._send(LevelChanged(run.level))
            if run.speed != old_speed:
                self._send(SpeedChanged(run.speed))
        except ValueError as error:
            _warn(f"{event!r} from Core skipped: {error}")
        except Exception as error:
            _warn(f"Game Manager could not use the score: {type(error).__name__}: {error}")

    def _on_player_hit(self, event: PlayerHit) -> None:
        """Đếm lần đụng rồi hỏi một câu. Không trừ tim."""
        try:
            self._run.hit()
        except Exception as error:
            _warn(f"Game Manager could not count the hit: {type(error).__name__}: {error}")
        self._reply_to_core(self._send_question)

    def _on_wrong_answer(self, event: WrongAnswer) -> None:
        """Trả lời sai hoặc hết giờ: trừ một tim, rồi cho chạy tiếp hoặc báo thua."""
        try:
            if self._run.lose_life():
                self._send(LivesChanged(self._run.lives, self._run.max_lives))
        except Exception as error:
            _warn(f"Game Manager could not take a life: {type(error).__name__}: {error}")
        self._reply_to_core(self._send_run_resumed)

    def _on_right_answer(self, event: RightAnswer) -> None:
        """Không gửi gì, Core tự chạy tiếp."""
        self._run.resume()

    def _reply_to_core(self, reply_if_alive: Callable[[], None]) -> None:
        """Còn tim thì làm `reply_if_alive`, hết tim thì báo thua.

        Core đứng yên chờ sau PlayerHit và WrongAnswer, không trả lời là game treo. Vì vậy gặp lỗi bất ngờ thì
        kết thúc lượt bằng GameOver.
        """
        try:
            if self._run.phase is RunPhase.OVER:
                self._end_run()
            else:
                reply_if_alive()
        except Exception as error:
            _warn(f"Game Manager could not answer Core ({type(error).__name__}: {error}), ending the run")
            if not self._game_over_sent:
                self._game_over_sent = True
                self._send(GameOver(final_score=0, new_best=False))

    def _send_run_resumed(self) -> None:
        self._send(RunResumed())

    def _send_question(self) -> None:
        """Gửi một câu hỏi ở cấp hiện tại; Quiz không có câu nào thì gửi NoQuestions."""
        question = self._quiz.get_question(self._run.level)
        if question is None:
            self._send(NoQuestions())
            return
        self._send(
            ShowQuiz(
                # `hit` có lỗi thì deaths có thể vẫn là 0, mà `death` phải từ 1 trở lên
                death=max(self._run.deaths, 1),
                level=question.level,
                topic=question.topic,
                text=question.text,
                choices=question.choices,
                answer=question.answer,
                answer_time=self._config.answer_time,
            )
        )

    def _end_run(self) -> None:
        """Báo thua, rồi lưu điểm cao nếu phá kỷ lục. Gọi lại sau khi đã thua thì chỉ gửi lại GameOver."""
        run = self._run
        final_score, new_best = run.score, run.new_best
        if self._game_over_sent:
            self._send(GameOver(final_score, new_best))
            return
        if new_best:
            self._send(HighScoreChanged(final_score))
        # Gửi trước khi ghi file, để Core chuyển sang màn hình thua ngay
        self._send(GameOver(final_score, new_best))
        # Chỉ đánh dấu khi đã gửi xong: lỗi trước đó thì `_reply_to_core` còn biết để gửi GameOver thay
        self._game_over_sent = True
        if new_best:
            # Nhớ kỷ lục mới cả khi ghi file lỗi, để các lượt sau vẫn so đúng
            self._high_score = final_score
            self._score_store.save(final_score)
