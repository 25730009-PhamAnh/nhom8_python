"""Chỗ thống nhất duy nhất giữa các module: channel và event.

Core, Manager (và sau này Quiz) không import nhau mà cùng import file này.
Channel nào chở event nào do hai bên dùng channel đó thống nhất, rồi ghi vào đây.

Thêm một event:
- Viết một class `@dataclass(frozen=True)`, khai báo luôn dữ liệu đi kèm.
- Docstring ghi rõ bên nào gửi và gửi lên channel nào.
- Dữ liệu chỉ là số, chữ, đúng/sai hoặc tuple.

Ví dụ (chưa phải event thật, issue nào cần thì thêm):

    @dataclass(frozen=True)
    class LivesChanged:
        # Manager gửi lên Channel.MANAGER khi số tim đổi (event thật thì viết thành docstring)
        lives: int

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
class PlayerHitObstacle:
    """Core gửi lên Channel.CORE mỗi lần nhân vật đụng chướng ngại vật, mỗi lần đụng gửi đúng một lần."""
