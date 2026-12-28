"""Chỗ thống nhất duy nhất giữa các module: channel và event.

Core và Manager không import nhau mà cùng import file này.
Channel nào chở event nào do hai bên dùng channel đó thống nhất, rồi ghi vào đây.

Thêm một event:
- Viết một class `@dataclass(frozen=True)`, khai báo luôn dữ liệu đi kèm.
- Docstring ghi rõ bên nào gửi và gửi lên channel nào.
- Dữ liệu chỉ là số, chữ, đúng/sai, tuple, hoặc một dataclass `frozen` chỉ chứa những thứ đó (như `Pattern`).

Ví dụ (rút gọn từ `LivesChanged` ở dưới):

    @dataclass(frozen=True)
    class LivesChanged:
        # Manager gửi lên Channel.MANAGER lúc bắt đầu lượt và mỗi lần số tim đổi (bản thật viết thành docstring)
        lives: int
        max_lives: int

Bên nhận viết một handler chỉ nhận đúng loại event đó, bus đọc loại từ chú thích kiểu:

    def on_lives_changed(event: LivesChanged) -> None: ...
    bus.listen(Channel.MANAGER, on_lives_changed)
"""

import math
from dataclasses import dataclass
from enum import Enum, auto


class Channel(Enum):
    """Các channel của bus, đặt tên theo bên gửi.

    - `CORE`: những chuyện Core báo lúc chơi (va chạm, trả lời sai...). Manager nghe channel này.
    - `MANAGER`: con số và kết quả Manager báo (mất tim, lên cấp...). Core nghe channel này.
    """

    CORE = auto()
    MANAGER = auto()


# --- Event ---
# Issue nào cần event thì thêm ở đây sau khi hai bên thống nhất.

# Pattern chướng ngại vật (#27)


@dataclass(frozen=True)
class PatternRequested:
    """Core gửi lên Channel.CORE khi hàng đợi pattern trống; vẫn trống thì gửi lại sau mỗi giây."""


# Độ cao của chướng ngại vật bay: "low" bay thấp, phải nhảy; "head" ngang đầu, phải cúi
HEIGHTS = ("low", "head")


@dataclass(frozen=True)
class PatternItem:
    """Một chướng ngại vật trong pattern. Dữ liệu sai thì ném ValueError ngay lúc tạo.

    - `id`: loại chướng ngại vật, là một id trong obstacles.json (Core kiểm tra id có thật không).
    - `x`: vị trí, px ở tốc độ gốc, đo từ đầu pattern, từ 0 trở lên.
    - `height`: một trong HEIGHTS với chướng ngại vật bay, None với chướng ngại vật dưới đất.
    """

    id: str
    x: float
    height: str | None = None

    def __post_init__(self) -> None:
        if not isinstance(self.id, str) or not self.id:
            raise ValueError(f"bad obstacle id {self.id!r}")
        # bool là lớp con của int trong Python nên phải loại riêng true/false.
        # So với math.inf để loại cả NaN và Infinity (json của Python đọc được): chúng làm pattern kẹt mãi
        if not isinstance(self.x, (int, float)) or isinstance(self.x, bool) or not 0 <= self.x < math.inf:
            raise ValueError(f"x of '{self.id}' must be a number >= 0, got {self.x!r}")
        if self.height is not None and self.height not in HEIGHTS:
            raise ValueError(f"height of '{self.id}' must be one of {', '.join(HEIGHTS)}, got {self.height!r}")


@dataclass(frozen=True)
class Pattern:
    """Một pattern: nhóm chướng ngại vật xuất hiện cùng nhau. Dữ liệu sai thì ném ValueError ngay lúc tạo.

    Manager tạo từ patterns.json rồi gửi trong PatternsAdded, Core kiểm tra, sắp lại theo `x` rồi sinh chướng ngại vật.
    `name` chỉ để in cảnh báo cho dễ đọc, để trống cũng được.

    Ví dụ: Pattern("bui roi ong", (PatternItem("bush", 0), PatternItem("bee", 450, "head")))
    """

    name: str
    items: tuple[PatternItem, ...]

    def __post_init__(self) -> None:
        if not isinstance(self.name, str):
            raise ValueError(f"name must be a string, got {self.name!r}")
        if (
            not isinstance(self.items, tuple)
            or not self.items
            or not all(isinstance(item, PatternItem) for item in self.items)
        ):
            raise ValueError("items must be a non-empty tuple of PatternItem")


@dataclass(frozen=True)
class PatternsAdded:
    """Manager gửi lên Channel.MANAGER: một hoặc nhiều pattern để Core xếp vào cuối hàng đợi, đúng thứ tự."""

    patterns: tuple[Pattern, ...]


# Va chạm (#8)


@dataclass(frozen=True)
class PlayerHit:
    """Core gửi lên Channel.CORE mỗi lần nhân vật đụng chướng ngại vật, mỗi lần đụng gửi đúng một lần.

    Core gửi ScoreChanged ngay trước event này, nên Manager đã có đúng điểm lúc đụng.
    Manager đếm lần đụng rồi trả lời bằng ShowQuiz, hoặc NoQuestions nếu Quiz không có câu nào.
    Riêng PlayerHit tới muộn sau khi đã thua thì trả lời bằng GameOver.
    Va chạm không trực tiếp làm mất tim.
    """


# HUD, màn hình bắt đầu và màn hình thua (#9, #13)


@dataclass(frozen=True)
class RunStarted:
    """Core gửi lên Channel.CORE khi người chơi bấm Space ở màn hình bắt đầu hoặc màn hình thua.

    Manager đặt lại số của lượt mới rồi gửi LivesChanged, LevelChanged, SpeedChanged, HighScoreChanged
    và PixelsPerPointChanged.
    Điểm do Core tự đếm và tự đưa về 0.
    """


@dataclass(frozen=True)
class LivesChanged:
    """Manager gửi lên Channel.MANAGER lúc bắt đầu lượt và mỗi lần số tim đổi.

    `max_lives` là số tim lúc bắt đầu lượt (lấy từ game config), để Core biết vẽ mấy tim rỗng.
    """

    lives: int
    max_lives: int


@dataclass(frozen=True)
class ScoreChanged:
    """Core gửi lên Channel.CORE mỗi khi điểm qua một mốc 100, và ngay trước mỗi PlayerHit.

    Core đếm điểm theo quãng đường; Manager dùng `score` để tính cấp độ và so với kỷ lục.
    Điểm đứng yên từ lúc đụng, nên lần gửi trước PlayerHit cũng là điểm cuối nếu người chơi thua.
    """

    score: int


# Các cấp độ, từ dễ tới khó
LEVELS = ("A1", "A2", "B1", "B2", "C1")


@dataclass(frozen=True)
class LevelChanged:
    """Manager gửi lên Channel.MANAGER lúc bắt đầu lượt và mỗi lần đổi cấp.

    `level` là một trong LEVELS.
    """

    level: str


@dataclass(frozen=True)
class SpeedChanged:
    """Manager gửi lên Channel.MANAGER lúc bắt đầu lượt và mỗi lần đổi tốc độ.

    `speed` là tốc độ chạy của nhân vật (px/giây), luôn lớn hơn 0 và không vượt `max_speed` trong game config.
    """

    speed: float


@dataclass(frozen=True)
class PixelsPerPointChanged:
    """Manager gửi lên Channel.MANAGER lúc bắt đầu lượt.

    `pixels_per_point` là số px phải chạy để được 1 điểm (lấy từ game config), luôn lớn hơn 0. Core dùng để đếm điểm.
    """

    pixels_per_point: float


@dataclass(frozen=True)
class HighScoreChanged:
    """Manager gửi lên Channel.MANAGER ngay khi Manager được tạo, lúc bắt đầu lượt và lúc thua nếu phá kỷ lục.

    Lượt nào phá kỷ lục thì gửi event này ngay trước GameOver, để màn hình thua hiện đúng điểm cao mới.
    """

    high_score: int


@dataclass(frozen=True)
class GameOver:
    """Manager gửi lên Channel.MANAGER khi hết tim, tức là thua.

    Mỗi lượt gửi một lần. Riêng PlayerHit hoặc WrongAnswer tới muộn sau khi đã thua thì Manager gửi lại,
    vì Core đứng yên chờ sau hai event đó.

    Gửi sau WrongAnswer làm mất tim cuối cùng, thay cho RunResumed. Gửi ngay, trước việc chậm như ghi file điểm cao.
    Core bỏ event này nếu lượt mới chưa có LivesChanged nào.
    `final_score` là điểm cuối của lượt, `new_best` cho biết lượt này có phá kỷ lục không.
    """

    final_score: int
    new_best: bool


# Bảng câu hỏi (#10)


@dataclass(frozen=True)
class ShowQuiz:
    """Manager gửi lên Channel.MANAGER sau PlayerHit, khi người chơi còn tim. Mỗi lần đụng hỏi một câu.

    Manager đã lấy sẵn một câu ở cấp hiện tại từ Quiz; Core chỉ hiện bảng câu hỏi, đếm giờ rồi so đáp án.
    Quiz không có câu nào thì Manager gửi NoQuestions thay vì event này.

    - `death`: số lần đụng của lượt này, tính cả lần vừa đụng (bảng câu hỏi hiện `Death #N`).
    - `level`, `topic`, `text`, `choices`: cấp độ, loại, nội dung và 4 đáp án của câu hỏi.
    - `answer`: vị trí đáp án đúng trong `choices`, đếm từ 0.
    - `answer_time`: số giây được trả lời (lấy từ game config), luôn lớn hơn 0.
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
    """Manager gửi lên Channel.MANAGER khi Quiz không có câu hỏi nào: lúc Manager được tạo, hoặc thay cho ShowQuiz.

    Core về màn hình bắt đầu, báo lỗi và không cho vào chơi.
    """


@dataclass(frozen=True)
class RunResumed:
    """Manager gửi lên Channel.MANAGER sau WrongAnswer, khi người chơi còn tim: Core cho lượt chạy tiếp.

    Core hiện xong đáp án đúng rồi mới chạy. Hết tim thì Manager gửi GameOver thay vì event này.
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
