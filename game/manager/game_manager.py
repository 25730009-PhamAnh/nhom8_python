"""Game Manager: nghe event của Core trên bus rồi gửi kết quả lại (Python thuần, không dùng pygame)."""

import sys

from game.events import Channel, EventBus
from game.events.definitions import (
    HighScoreChanged,
    LevelChanged,
    LivesChanged,
    PatternRequested,
    PatternsAdded,
    RunStarted,
    ScoreChanged,
)
from game.manager.config import load_config
from game.manager.pattern_bank import PatternBank
from game.manager.run_state import RunState
from game.manager.score_store import ScoreStore


def _warn(message: str) -> None:
    """In một dòng cảnh báo ra stderr (giống config.py và pattern_bank.py)."""
    print(f"Warning: {message}", file=sys.stderr)


class GameManager:
    """Nghe `Channel.CORE` (những chuyện Core báo) và trả lời lên `Channel.MANAGER`.

    Hiện làm các việc:
    - Vừa tạo xong: gửi `HighScoreChanged` để màn hình bắt đầu có điểm cao.
    - `RunStarted`: đặt lại số của lượt mới rồi gửi tim, điểm, cấp độ, điểm cao.
    - `PatternRequested`: bốc một pattern từ patterns.json và gửi `PatternsAdded`.
    Va chạm và trả lời câu hỏi sẽ thêm vào đây khi có event của Core. Mọi con số đọc từ data/config.json.

    Phải tạo GameManager SAU Game (xem main.py): Manager gửi `HighScoreChanged` ngay trong constructor,
    và bus bỏ event lúc chưa có ai nghe. Bus giữ handler nên không cần giữ biến GameManager ở main.py.
    """

    def __init__(self, bus: EventBus) -> None:
        self._bus = bus
        # Mọi con số chỉnh được (số tim, tốc độ, điểm mỗi cấp...) lấy từ đây, không viết cứng trong code
        self._config = load_config()
        self._score_store = ScoreStore(self._config.high_score_path)
        # Kỷ lục đã lưu trong file. Chỉ đổi khi lượt phá kỷ lục kết thúc và ghi file xong
        self._high_score = self._score_store.load()
        self._run = RunState(self._config)
        self._pattern_bank = PatternBank()
        # Handler chạy trên luồng của channel CORE chứ không phải vòng lặp game. Mọi handler của
        # Manager đều nghe channel này nên chạy lần lượt trên một luồng, không cần khoá dữ liệu
        bus.listen(Channel.CORE, self._on_pattern_requested)
        bus.listen(Channel.CORE, self._on_run_started)
        # Gửi sau cùng, khi Manager đã sẵn sàng: Core (tạo trước) đang nghe nên nhận được ngay
        bus.send(Channel.MANAGER, HighScoreChanged(self._high_score))

    def _on_pattern_requested(self, event: PatternRequested) -> None:
        """Core xin pattern: bốc một pattern rồi gửi PatternsAdded lên Channel.MANAGER, không chờ.

        Mỗi lần trả đúng một pattern: Core xin lại ngay khi hàng đợi trống nên không thiếu pattern,
        và cấp độ mới (sau này) có hiệu lực từ pattern kế tiếp.
        """
        self._bus.send(Channel.MANAGER, PatternsAdded((self._pattern_bank.pick(),)))

    def _on_run_started(self, event: RunStarted) -> None:
        """Lượt mới: tim đầy, chưa đụng lần nào, điểm 0, cấp A1; rồi gửi đủ bốn số theo đúng thứ tự.

        Thứ tự: LivesChanged, ScoreChanged, LevelChanged, HighScoreChanged. Lượt bị bỏ dở bằng Esc
        không cần xử lý gì: lượt sau bắt đầu ở đây và không ghi file điểm cao.
        """
        try:
            run = self._run
            run.start(self._high_score)
            self._bus.send(Channel.MANAGER, LivesChanged(run.lives, run.max_lives))
            self._bus.send(Channel.MANAGER, ScoreChanged(run.score))
            self._bus.send(Channel.MANAGER, LevelChanged(run.level))
            self._bus.send(Channel.MANAGER, HighScoreChanged(run.best))
        except Exception as err:
            # Bus cũng bắt lỗi, nhưng tự báo ở đây cho rõ event nào hỏng
            _warn(f"Game Manager could not start the run: {type(err).__name__}: {err}")
