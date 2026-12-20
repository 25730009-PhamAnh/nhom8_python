"""Điểm khởi chạy của game: tạo bus chung, mở cửa sổ và chạy vòng lặp của Game Core.

Thoát game thì bus đưa nốt các event đang chờ rồi dừng.
"""

from game.core.game import Game
from game.events import EventBus


def main() -> None:
    with EventBus() as bus:
        Game(bus).run()


if __name__ == "__main__":
    main()
