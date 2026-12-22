"""Điểm khởi chạy của game: tạo bus chung, mở cửa sổ, tạo Game Manager giả rồi chạy vòng lặp của Game Core.

Thoát game thì bus đưa nốt các event đang chờ rồi dừng.
"""

from game.core.fake_manager import FakeGameManager
from game.core.game import Game
from game.events import EventBus


def main() -> None:
    with EventBus() as bus:
        game = Game(bus)
        # Tạm, #15 thay bằng Game Manager thật. Phải tạo sau Game: Manager gửi điểm cao ngay khi
        # được tạo, mà bus bỏ event nếu lúc gửi chưa có ai nghe.
        FakeGameManager(bus)
        game.run()


if __name__ == "__main__":
    main()
