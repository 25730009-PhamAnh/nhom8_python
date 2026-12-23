"""Điểm khởi chạy của game: tạo bus chung, mở cửa sổ, tạo Game Manager rồi chạy vòng lặp của Game Core.

Thoát game thì bus đưa nốt các event đang chờ rồi dừng.
"""

from game.core.fake_manager import FakeGameManager
from game.core.game import Game
from game.events import EventBus
from game.manager import GameManager


def main() -> None:
    with EventBus() as bus:
        # Tạo Game trước: Manager gửi điểm cao ngay khi được tạo, mà bus bỏ event nếu lúc gửi
        # chưa có ai nghe. Game chưa gửi event nào trước khi chạy nên Manager không lỡ gì.
        # Bus giữ handler của Manager nên không cần giữ biến
        game = Game(bus)
        GameManager(bus)
        # Tạm, phải tạo sau Manager thật: làm những việc Manager thật chưa làm. Khi nào bỏ được thì xem fake_manager.py
        FakeGameManager(bus)
        game.run()


if __name__ == "__main__":
    main()
