"""Game Manager: nghe event của Core trên bus rồi gửi kết quả lại (Python thuần, không dùng pygame)."""

from game.events import Channel, EventBus
from game.events.definitions import PatternRequested, PatternsAdded
from game.manager.config import load_config
from game.manager.pattern_bank import PatternBank


class GameManager:
    """Nghe `Channel.CORE` (những chuyện Core báo) và trả lời lên `Channel.MANAGER`.

    Hiện mới làm một việc: Core xin pattern chướng ngại vật (`PatternRequested`) thì Manager
    bốc một pattern từ patterns.json và gửi `PatternsAdded`. Điểm, tim, tốc độ, cấp độ sẽ thêm
    vào đây sau, mỗi event mới là một handler mới. Các con số của chúng đọc từ data/config.json.

    Phải tạo GameManager trước khi Core gửi event đầu tiên (xem main.py): bus bỏ event
    chưa có ai nghe. Bus giữ handler nên không cần giữ biến GameManager ở main.py.
    """

    def __init__(self, bus: EventBus) -> None:
        self._bus = bus
        # Mọi con số chỉnh được (số tim, tốc độ, điểm mỗi cấp, thời gian trả lời...) lấy từ đây,
        # không viết cứng trong code. Chưa có handler nào dùng tới; điểm, tốc độ, câu hỏi sẽ thêm sau
        self._config = load_config()
        self._pattern_bank = PatternBank()
        # Handler chạy trên luồng của channel CORE chứ không phải vòng lặp game. Mọi handler của
        # Manager đều nghe channel này nên chạy lần lượt trên một luồng, không cần khoá dữ liệu
        bus.listen(Channel.CORE, self._on_pattern_requested)

    def _on_pattern_requested(self, event: PatternRequested) -> None:
        """Core xin pattern: bốc một pattern rồi gửi PatternsAdded lên Channel.MANAGER, không chờ.

        Mỗi lần trả đúng một pattern: Core xin lại ngay khi hàng đợi trống nên không thiếu pattern,
        và cấp độ mới (sau này) có hiệu lực từ pattern kế tiếp.
        """
        self._bus.send(Channel.MANAGER, PatternsAdded((self._pattern_bank.pick(),)))
