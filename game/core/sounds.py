"""Âm thanh của game: nạp sáu tiếng trong assets/sounds một lần lúc mở game rồi phát khi Game gọi."""

import sys
from enum import Enum

import pygame

from game.core.assets import load_sound


class Sound(Enum):
    """Các tiếng của game (spec mục 10). Giá trị là tên file trong assets/sounds, không có đuôi."""

    JUMP = "jump"  # nhảy
    HIT = "hit"  # đụng chướng ngại vật
    RIGHT = "right"  # trả lời đúng
    WRONG = "wrong"  # trả lời sai hoặc hết giờ
    LEVEL_UP = "level_up"  # lên cấp
    GAME_OVER = "game_over"  # thua


class SoundPlayer:
    """Phát các tiếng của game. Thiếu file nào thì tiếng đó im lặng, máy không có thiết bị âm thanh thì im lặng hết.

    Phải tạo sau pygame.init(). Chỉ gọi từ vòng lặp game, không gọi từ handler của bus (handler không được dùng pygame).
    """

    def __init__(self) -> None:
        # Không mở được thiết bị âm thanh thì pygame.init() không báo lỗi, chỉ là mixer chưa được bật
        if pygame.mixer.get_init() is None:
            print("Warning: no audio device, playing without sound", file=sys.stderr)
        self._sounds = {sound: load_sound(sound.value) for sound in Sound}

    def play(self, sound: Sound) -> None:
        """Phát một tiếng, không chờ phát xong; các tiếng phát chồng lên nhau được."""
        loaded = self._sounds[sound]
        if loaded is not None:
            loaded.play()
