"""Game Manager: nghe event của Core trên bus rồi gửi kết quả lại (Python thuần, không dùng pygame)."""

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
    """In một dòng cảnh báo ra stderr (giống config.py và pattern_bank.py)."""
    print(f"Warning: {message}", file=sys.stderr)


class GameManager:
    """Nghe `Channel.CORE` (những chuyện Core báo) và trả lời lên `Channel.MANAGER`.

    - Vừa tạo xong: gửi `HighScoreChanged` để màn hình bắt đầu có điểm cao; Quiz không có câu nào thì gửi `NoQuestions`.
    - `RunStarted`: đặt lại số của lượt mới rồi gửi `LivesChanged`, `LevelChanged`, `SpeedChanged`, `HighScoreChanged`,
      `PixelsPerPointChanged`.
    - `ScoreChanged` (Core đếm điểm): nhớ điểm, đổi cấp thì gửi `LevelChanged`, đổi tốc độ thì gửi `SpeedChanged`.
    - `PlayerHit`: đếm lần đụng (không trừ tim) rồi trả lời `ShowQuiz`; tới muộn sau khi đã thua thì `GameOver`.
    - `WrongAnswer` (gồm cả hết giờ): trừ một tim, gửi `LivesChanged`, rồi trả lời `RunResumed` hoặc `GameOver`.
    - `RightAnswer`: lượt chạy tiếp, không gửi gì.
    - `PatternRequested`: bốc một pattern hợp với cấp độ từ patterns.json và gửi `PatternsAdded`.
    `ShowQuiz` chở luôn câu hỏi: Manager hỏi Quiz, Core không biết tới Quiz.
    Quiz không có câu nào thì thay bằng `NoQuestions`.
    Event tới sai thời điểm (xem `RunPhase`) không làm đổi số nào.
    Mọi con số đọc từ data/config.json. BEST đứng yên trong lượt, chỉ đổi lúc thua nếu phá kỷ lục.

    Phải tạo GameManager SAU Game (xem main.py): Manager gửi `HighScoreChanged` ngay trong constructor,
    và bus bỏ event lúc chưa có ai nghe. Bus giữ handler nên không cần giữ biến GameManager ở main.py.
    """

    def __init__(self, bus: EventBus) -> None:
        self._bus = bus
        # Mọi con số chỉnh được (số tim, tốc độ, điểm mỗi cấp...) lấy từ đây, không viết cứng trong code
        self._config = load_config()
        self._score_store = ScoreStore(self._config.high_score_path)
        # Kỷ lục hiện tại: đọc từ file lúc mở game, đổi khi một lượt phá kỷ lục kết thúc
        self._high_score = self._score_store.load()
        self._run = RunState(self._config)
        self._run.start(self._high_score)
        # Lượt này đã gửi GameOver chưa. Rồi thì event tới muộn chỉ được nhắc lại kết quả, không ghi file lần nữa
        self._game_over_sent = False
        self._pattern_bank = PatternBank()
        self._quiz = QuizBank()
        # Handler chạy trên luồng của channel CORE chứ không phải vòng lặp game. Mọi handler của
        # Manager đều nghe channel này nên chạy lần lượt trên một luồng, không cần khoá dữ liệu
        bus.listen(Channel.CORE, self._on_pattern_requested)
        bus.listen(Channel.CORE, self._on_run_started)
        bus.listen(Channel.CORE, self._on_score_changed)
        bus.listen(Channel.CORE, self._on_player_hit)
        bus.listen(Channel.CORE, self._on_wrong_answer)
        bus.listen(Channel.CORE, self._on_right_answer)
        # Gửi sau cùng, khi Manager đã sẵn sàng: Core (tạo trước) đang nghe nên nhận được ngay
        self._send(HighScoreChanged(self._high_score))
        if self._quiz.is_empty:
            self._send(NoQuestions())

    def _send(self, event: object) -> None:
        """Gửi một event lên Channel.MANAGER."""
        self._bus.send(Channel.MANAGER, event)

    def _on_pattern_requested(self, event: PatternRequested) -> None:
        """Core xin pattern: bốc một pattern hợp với cấp độ hiện tại rồi gửi PatternsAdded lên Channel.MANAGER, không chờ.

        Mỗi lần trả đúng một pattern: Core xin lại ngay khi hàng đợi trống nên không thiếu pattern,
        và cấp độ mới có hiệu lực từ pattern kế tiếp.
        """
        self._send(PatternsAdded((self._pattern_bank.pick(self._run.level),)))

    def _on_run_started(self, event: RunStarted) -> None:
        """Lượt mới: tim đầy, chưa đụng lần nào, điểm 0, cấp A1, tốc độ đầu; rồi gửi đủ năm số theo đúng thứ tự.

        Thứ tự: LivesChanged, LevelChanged, SpeedChanged, HighScoreChanged, PixelsPerPointChanged.
        Điểm do Core tự đếm và tự đưa về 0 nên không gửi.
        Lượt bị bỏ dở bằng Esc không cần xử lý gì: lượt sau bắt đầu ở đây và không ghi file điểm cao.
        """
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
        except Exception as err:
            # Bus cũng bắt lỗi, nhưng tự báo ở đây cho rõ event nào hỏng
            _warn(f"Game Manager could not start the run: {type(err).__name__}: {err}")

    def _on_score_changed(self, event: ScoreChanged) -> None:
        """Core báo điểm (mỗi mốc 100 điểm và ngay trước PlayerHit): nhớ điểm rồi báo số nào vừa đổi.

        Đổi cấp thì gửi LevelChanged, đổi tốc độ thì gửi SpeedChanged.
        Không gửi HighScoreChanged ở đây: BEST đứng yên trong lượt. Điểm sai thì in cảnh báo và giữ điểm cũ.
        Đang hỏi hoặc đã thua thì RunState bỏ qua, điểm đứng yên.
        """
        try:
            run = self._run
            old_level, old_speed = run.level, run.speed
            run.set_score(event.score)
            if run.level != old_level:
                self._send(LevelChanged(run.level))
            if run.speed != old_speed:
                self._send(SpeedChanged(run.speed))
        except ValueError as err:
            _warn(f"{event!r} from Core skipped: {err}")
        except Exception as err:
            _warn(f"Game Manager could not use the score: {type(err).__name__}: {err}")

    def _on_player_hit(self, event: PlayerHit) -> None:
        """Đụng chướng ngại vật: đếm thêm một lần đụng, không trừ tim, rồi trả lời Core.

        Core đứng yên chờ sau PlayerHit, nên lỗi gì cũng phải trả lời (xem `_answer`).
        """
        try:
            self._run.hit()
        except Exception as err:
            _warn(f"Game Manager could not count the hit: {type(err).__name__}: {err}")
        self._answer(self._ask)

    def _on_wrong_answer(self, event: WrongAnswer) -> None:
        """Trả lời sai hoặc hết giờ: mất một tim, gửi LivesChanged, rồi trả lời Core.

        Core đứng yên chờ sau WrongAnswer, nên lỗi gì cũng phải trả lời (xem `_answer`).
        """
        try:
            if self._run.lose_life():
                self._send(LivesChanged(self._run.lives, self._run.max_lives))
        except Exception as err:
            _warn(f"Game Manager could not take a life: {type(err).__name__}: {err}")
        self._answer(self._resume)

    def _on_right_answer(self, event: RightAnswer) -> None:
        """Trả lời đúng: lượt quay lại đang chạy. Không gửi gì, Core tự chạy tiếp."""
        self._run.resume()

    def _answer(self, if_alive: Callable[[], None]) -> None:
        """Trả lời Core sau PlayerHit hoặc WrongAnswer: còn tim thì làm `if_alive` (hỏi hoặc chạy tiếp), hết tim thì GameOver.

        Luôn gửi một trong các event đó, kể cả khi có lỗi hoặc event tới sai thời điểm, vì Core đứng yên chờ: không trả lời là game treo.
        Lỗi bất ngờ thì in cảnh báo rồi kết thúc lượt bằng GameOver, vì lúc đó số trong Manager không còn đáng tin.
        """
        try:
            if self._run.phase is RunPhase.OVER:
                self._end_run()
            else:
                if_alive()
        except Exception as err:
            _warn(f"Game Manager could not answer Core ({type(err).__name__}: {err}), ending the run")
            if not self._game_over_sent:
                self._game_over_sent = True
                self._send(GameOver(final_score=0, new_best=False))

    def _resume(self) -> None:
        """Trả lời sai mà còn tim: báo Core chạy tiếp, không hỏi thêm câu nào."""
        self._send(RunResumed())

    def _ask(self) -> None:
        """Lấy từ Quiz một câu ở cấp hiện tại rồi gửi cho Core; Quiz không có câu nào thì gửi NoQuestions."""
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
        """Hết tim: báo thua ngay, ghi file điểm cao sau.

        Điểm cuối là điểm Core báo ngay trước PlayerHit; từ lúc đụng điểm đứng yên nên số này đúng.
        Lượt phá kỷ lục thì gửi HighScoreChanged ngay trước GameOver, để màn hình thua hiện đúng điểm cao mới.
        Event tới muộn sau khi đã thua thì chỉ gửi lại GameOver của lượt đó, không ghi file lần nữa.
        """
        run = self._run
        final_score, new_best = run.score, run.new_best
        if self._game_over_sent:
            self._send(GameOver(final_score, new_best))
            return
        if new_best:
            self._send(HighScoreChanged(final_score))
        # Gửi trước việc chậm (ghi file), để Core chuyển sang màn hình thua ngay
        self._send(GameOver(final_score, new_best))
        # Chỉ đánh dấu khi đã gửi xong: lỗi trước đó thì `_answer` còn biết để gửi GameOver thay
        self._game_over_sent = True
        if new_best:
            # Nhớ kỷ lục mới cả khi ghi file lỗi (ScoreStore đã in cảnh báo), để các lượt sau trong lần chơi này vẫn đúng
            self._high_score = final_score
            self._score_store.save(final_score)
