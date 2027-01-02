"""Điểm khởi chạy của game."""

from game.core.game import Game
from game.events import EventBus
from game.manager import GameManager


def main() -> None:
    with EventBus() as bus:
        # Tạo Game trước: Manager gửi các cấp và điểm cao ngay khi được tạo, mà bus bỏ event nếu chưa có ai nghe
        game = Game(bus)
        GameManager(bus)
        game.run()


if __name__ == "__main__":
    main()
