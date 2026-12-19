"""Điểm khởi chạy của game: mở cửa sổ và chạy vòng lặp của Game Core."""

from game.core.game import Game


def main() -> None:
    Game().run()


if __name__ == "__main__":
    main()
