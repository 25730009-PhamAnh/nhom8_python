"""Chỗ thống nhất duy nhất giữa các module: channel và event.

Core, Manager (và sau này Quiz) không import nhau mà cùng import file này.
Channel nào chở event nào do hai bên dùng channel đó thống nhất, rồi ghi vào đây.

Thêm một event:
- Viết một class `@dataclass(frozen=True)`, khai báo luôn dữ liệu đi kèm.
- Docstring ghi rõ bên nào gửi và gửi lên channel nào.
- Dữ liệu chỉ là số, chữ, đúng/sai hoặc tuple.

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


@dataclass(frozen=True)
class PatternsAdded:
    """Manager gửi lên Channel.MANAGER: một hoặc nhiều pattern để Core xếp vào cuối hàng đợi, đúng thứ tự.

    Mỗi pattern là `(name, obstacles)`. `obstacles` viết giống `obstacles` của một pattern trong
    patterns.json, chỉ đổi list thành tuple: ("rock", 0) với chướng ngại vật dưới đất,
    ("bee", 450, "head") với chướng ngại vật bay. `name` chỉ để in cảnh báo cho dễ đọc, để trống cũng được.

    Ví dụ: PatternsAdded(patterns=(("mot cuc da", (("rock", 0),)), ("", (("bee", 0, "head"), ("spikes", 450)))))
    """

    patterns: tuple[tuple[str, tuple[tuple, ...]], ...]


# Va chạm (#8)


@dataclass(frozen=True)
class PlayerHit:
    """Core gửi lên Channel.CORE mỗi lần nhân vật đụng chướng ngại vật, mỗi lần đụng gửi đúng một lần.

    Core gửi ScoreChanged ngay trước event này, nên Manager đã có đúng điểm lúc đụng.
    Manager đếm lần đụng rồi trả lời bằng ShowQuiz (còn tim) hoặc GameOver (hết tim).
    Va chạm không trực tiếp làm mất tim.
    """


# HUD, màn hình bắt đầu và màn hình thua (#9, #13)


@dataclass(frozen=True)
class RunStarted:
    """Core gửi lên Channel.CORE khi người chơi bấm Space ở màn hình bắt đầu hoặc màn hình thua.

    Manager đặt lại số của lượt mới rồi gửi LivesChanged, LevelChanged, SpeedChanged và HighScoreChanged.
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

    Gửi sau PlayerHit hoặc WrongAnswer, thay cho ShowQuiz. Gửi ngay, trước việc chậm như ghi file điểm cao.
    Core bỏ event này nếu lượt mới chưa có LivesChanged nào.
    `final_score` là điểm cuối của lượt, `new_best` cho biết lượt này có phá kỷ lục không.
    """

    final_score: int
    new_best: bool


# Bảng câu hỏi (#10)


@dataclass(frozen=True)
class ShowQuiz:
    """Manager gửi lên Channel.MANAGER sau PlayerHit hoặc WrongAnswer, khi người chơi còn tim.

    Core hỏi Quiz một câu ở cấp hiện tại rồi hiện bảng câu hỏi. Hết tim thì Manager gửi GameOver thay vì event này.
    `death` là số lần đụng của lượt này, tính cả lần vừa đụng (bảng câu hỏi hiện `Death #N`).
    Trả lời sai thì `death` giữ nguyên vì chưa đụng thêm.
    """

    death: int


@dataclass(frozen=True)
class RightAnswer:
    """Core gửi lên Channel.CORE ngay lúc người chơi chọn đúng đáp án."""


@dataclass(frozen=True)
class WrongAnswer:
    """Core gửi lên Channel.CORE ngay lúc người chơi chọn sai hoặc hết giờ.

    Manager trừ một tim, gửi LivesChanged, rồi gửi ShowQuiz nếu còn tim hoặc GameOver nếu hết tim.
    """
