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

from enum import Enum, auto


class Channel(Enum):
    """Các channel của bus, đặt tên theo bên gửi.

    - `CORE`: những chuyện Core báo lúc chơi (va chạm, trả lời sai...). Manager nghe channel này.
    - `MANAGER`: con số và kết quả Manager báo (mất tim, lên cấp...). Core nghe channel này.
    """

    CORE = auto()
    MANAGER = auto()


# --- Event ---
# Chưa có event nào. Issue nào cần event thì thêm ở đây sau khi hai bên thống nhất.
