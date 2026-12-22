"""Điểm khởi chạy của game: tạo bus chung, mở cửa sổ và chạy vòng lặp của Game Core.

Thoát game thì bus đưa nốt các event đang chờ rồi dừng.
"""

from game.core.game import Game
from game.events import EventBus
from game.manager import GameManager


def main() -> None:
    with EventBus() as bus:
        # Tạo Manager trước Game: Manager phải nghe bus trước khi Core gửi event đầu tiên,
        # nếu không event bị bỏ. Bus giữ handler của Manager nên không cần giữ biến
        GameManager(bus)
        Game(bus).run()


if __name__ == "__main__":
    main()
