"""Channel và event dùng chung giữa Core và Manager.

Thêm event: viết một class `@dataclass(frozen=True)`, docstring ghi bên nào gửi, lên channel nào, lúc nào.
Dữ liệu chỉ là số, chữ, đúng/sai, tuple, hoặc dataclass `frozen` chứa những thứ đó.
"""

import math
from dataclasses import dataclass
from enum import Enum, auto


class Channel(Enum):
    """Các channel của bus, đặt tên theo bên gửi: Core gửi lên CORE, Manager gửi lên MANAGER."""

    CORE = auto()
    MANAGER = auto()


# Pattern chướng ngại vật


@dataclass(frozen=True)
class PatternRequested:
    """Core gửi lên Channel.CORE khi hàng đợi pattern trống; vẫn trống thì gửi lại sau mỗi giây."""


# Độ cao của chướng ngại vật bay: "low" thì phải nhảy, "head" thì phải cúi
HEIGHTS = ("low", "head")


@dataclass(frozen=True)
class PatternItem:
    """Một chướng ngại vật trong pattern. Dữ liệu sai thì ném ValueError lúc tạo.

    - `id`: một id trong obstacles.json (Core kiểm tra id có thật không).
    - `x`: px ở tốc độ gốc, đo từ đầu pattern, từ 0 trở lên.
    - `height`: một trong HEIGHTS với chướng ngại vật bay, None với chướng ngại vật dưới đất.
    """

    id: str
    x: float
    height: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.id, str) or not self.id:
            raise ValueError(f"bad obstacle id {self.id!r}")
        # bool cũng là int nên phải loại riêng; NaN và Infinity làm pattern kẹt mãi
        if not isinstance(self.x, (int, float)) or isinstance(self.x, bool) or not 0 <= self.x < math.inf:
            raise ValueError(f"x of '{self.id}' must be a number >= 0, got {self.x!r}")
        if self.height is not None and self.height not in HEIGHTS:
            raise ValueError(f"height of '{self.id}' must be one of {', '.join(HEIGHTS)}, got {self.height!r}")


DEFAULT_REST = 420.0  # px ở tốc độ gốc, khoảng nghỉ sau một pattern không ghi `rest`


@dataclass(frozen=True)
class Pattern:
    """Nhóm chướng ngại vật xuất hiện cùng nhau. Dữ liệu sai thì ném ValueError lúc tạo.

    - `name`: chỉ để in cảnh báo, để trống cũng được.
    - `rest`: px ở tốc độ gốc, từ chướng ngại vật cuối tới pattern kế tiếp, lớn hơn 0.

    Ví dụ: Pattern("bui roi ong", (PatternItem("bush", 0), PatternItem("bee", 450, "head")))
    """

    name: str
    items: tuple[PatternItem, ...]
    rest: float = DEFAULT_REST

    def __post_init__(self) -> None:
        if not isinstance(self.name, str):
            raise ValueError(f"name must be a string, got {self.name!r}")
        if (
            not isinstance(self.items, tuple)
            or not self.items
            or not all(isinstance(item, PatternItem) for item in self.items)
        ):
            raise ValueError("items must be a non-empty tuple of PatternItem")
        if not isinstance(self.rest, (int, float)) or isinstance(self.rest, bool) or not 0 < self.rest < math.inf:
            raise ValueError(f"rest must be a number > 0, got {self.rest!r}")


@dataclass(frozen=True)
class PatternsAdded:
    """Manager gửi lên Channel.MANAGER: các pattern để Core xếp vào cuối hàng đợi, đúng thứ tự."""

    patterns: tuple[Pattern, ...]


# Va chạm


@dataclass(frozen=True)
class PlayerHit:
    """Core gửi lên Channel.CORE mỗi lần nhân vật đụng chướng ngại vật, ngay sau ScoreChanged.

    Manager trả lời bằng ShowQuiz, hoặc NoQuestions nếu Quiz không có câu nào.
    Tới muộn sau khi đã thua thì trả lời bằng GameOver.
    """


# HUD, màn hình bắt đầu và màn hình thua


@dataclass(frozen=True)
class LevelListChanged:
    """Manager gửi lên Channel.MANAGER: tên các cấp người chơi chọn được, từ dễ tới khó, ít nhất một cấp.

    Gửi khi vừa được tạo và mỗi lần bắt đầu lượt, vì Quiz Manager cho thêm, đổi tên và xoá cấp.
    Không gửi khi chưa có cấp nào.
    """

    levels: tuple[str, ...]


@dataclass(frozen=True)
class RunStarted:
    """Core gửi lên Channel.CORE khi người chơi bắt đầu lượt mới, kèm cấp đã chọn.

    Manager trả lời bằng LivesChanged, LevelChanged, SpeedChanged, HighScoreChanged và PixelsPerPointChanged, rồi
    đọc lại câu hỏi và cấp từ Quiz Manager và gửi HighScoreChanged của từng cấp, LevelListChanged.
    """

    level: str


@dataclass(frozen=True)
class LivesChanged:
    """Manager gửi lên Channel.MANAGER lúc bắt đầu lượt và mỗi lần số tim đổi.

    `max_lives` là số tim lúc bắt đầu lượt.
    """

    lives: int
    max_lives: int


@dataclass(frozen=True)
class ScoreChanged:
    """Core gửi lên Channel.CORE mỗi khi điểm qua một mốc 100, và ngay trước mỗi PlayerHit.

    Điểm đứng yên từ lúc đụng, nên lần gửi trước PlayerHit cũng là điểm cuối nếu người chơi thua.
    """

    score: int


@dataclass(frozen=True)
class LevelChanged:
    """Manager gửi lên Channel.MANAGER lúc bắt đầu lượt: cấp của cả lượt."""

    level: str


@dataclass(frozen=True)
class SpeedChanged:
    """Manager gửi lên Channel.MANAGER lúc bắt đầu lượt và mỗi lần đổi tốc độ (px/giây, luôn lớn hơn 0)."""

    speed: float


@dataclass(frozen=True)
class PixelsPerPointChanged:
    """Manager gửi lên Channel.MANAGER lúc bắt đầu lượt: số px phải chạy để được 1 điểm, luôn lớn hơn 0."""

    pixels_per_point: float


@dataclass(frozen=True)
class HighScoreChanged:
    """Manager gửi lên Channel.MANAGER: điểm cao của một cấp.

    Gửi cho đủ các cấp ngay trước mỗi LevelListChanged, cho cấp đang chơi lúc bắt đầu lượt, và ngay trước GameOver
    nếu phá kỷ lục.
    """

    level: str
    high_score: int


@dataclass(frozen=True)
class GameOver:
    """Manager gửi lên Channel.MANAGER khi hết tim, mỗi lượt một lần.

    PlayerHit hoặc WrongAnswer tới muộn sau khi đã thua thì Manager gửi lại, vì Core đứng yên chờ sau hai event đó.
    Core bỏ event này nếu lượt mới chưa có LivesChanged nào.
    """

    final_score: int
    new_best: bool


# Bảng câu hỏi


@dataclass(frozen=True)
class ShowQuiz:
    """Manager gửi lên Channel.MANAGER sau PlayerHit, kèm một câu hỏi.

    - `death`: số lần đụng của lượt này, tính cả lần vừa đụng.
    - `answer`: vị trí đáp án đúng trong `choices`, đếm từ 0.
    - `answer_time`: số giây được trả lời, luôn lớn hơn 0.
    """

    death: int
    level: str
    topic: str
    text: str
    choices: tuple[str, ...]
    answer: int
    answer_time: float


@dataclass(frozen=True)
class NoQuestions:
    """Manager gửi lên Channel.MANAGER khi Quiz không có câu hỏi nào: lúc vừa được tạo, hoặc thay cho ShowQuiz.

    Core về màn hình bắt đầu, báo lỗi và không cho vào chơi.
    """


@dataclass(frozen=True)
class RunResumed:
    """Manager gửi lên Channel.MANAGER sau WrongAnswer khi còn tim: Core hiện xong đáp án đúng thì chạy tiếp.

    Trả lời đúng thì Core tự chạy tiếp, không cần event này.
    """


@dataclass(frozen=True)
class RightAnswer:
    """Core gửi lên Channel.CORE ngay lúc người chơi chọn đúng đáp án."""


@dataclass(frozen=True)
class WrongAnswer:
    """Core gửi lên Channel.CORE ngay lúc người chơi chọn sai hoặc hết giờ.

    Manager trừ một tim, gửi LivesChanged, rồi gửi RunResumed nếu còn tim hoặc GameOver nếu hết tim.
    """
