"""Điểm khởi chạy của game: tạo bus chung, mở cửa sổ, tạo Game Manager rồi chạy vòng lặp của Game Core.

Thoát game thì bus đưa nốt các event đang chờ rồi dừng.
"""

from game.core.game import Game
from game.events import EventBus
from game.manager import GameManager


def main() -> None:
    with EventBus() as bus:
        game = Game(bus)
        # Tạo Manager sau Game: Manager gửi HighScoreChanged ngay khi được tạo, Core phải nghe trước,
        # nếu không event bị bỏ. Game.__init__ không gửi event nào nên Manager không lỡ event nào của Core.
        # Bus giữ handler của Manager nên không cần giữ biến
        GameManager(bus)
        game.run()


if __name__ == "__main__":
    main()
