"""Nạp hình, font và âm thanh trong assets; thiếu hoặc hỏng thì dùng đồ thay thế."""

import sys
from pathlib import Path

import pygame

from game.core import settings

IMAGES_DIR = Path(__file__).resolve().parents[2] / "assets" / "images"
FONTS_DIR = Path(__file__).resolve().parents[2] / "assets" / "fonts"
SOUNDS_DIR = Path(__file__).resolve().parents[2] / "assets" / "sounds"

# Nhớ font hỏng để chỉ cảnh báo một lần, vì một file được nạp với nhiều cỡ chữ
_broken_fonts: set[Path] = set()


def _try_load(name: str) -> pygame.Surface | None:
    """Nạp một hình; thiếu hoặc hỏng thì trả None. Phải gọi sau pygame.display.set_mode()."""
    path = IMAGES_DIR / name
    if not path.is_file():
        return None
    try:
        return pygame.image.load(path).convert_alpha()
    except (pygame.error, OSError) as err:
        # Không in ra stdout: đường dẫn có tiếng Việt làm stdout lỗi nếu terminal không dùng UTF-8
        print(f"Warning: cannot load {path}: {err}", file=sys.stderr)
        return None


def load_image(name: str, fallback: pygame.Surface) -> pygame.Surface:
    """Nạp hình `name`, không được thì trả `fallback`."""
    image = _try_load(name)
    return fallback if image is None else image


def load_frames(prefix: str, fallback: list[pygame.Surface]) -> list[pygame.Surface]:
    """Nạp `{prefix}_1.png`, `{prefix}_2.png`... tới file đầu tiên không nạp được; không có khung nào thì `fallback`."""
    frames = []
    while (image := _try_load(f"{prefix}_{len(frames) + 1}.png")) is not None:
        frames.append(image)
    return frames or fallback


def load_font(name: str, size: int) -> pygame.font.Font:
    """Nạp font `name` với cỡ `size`; thiếu hoặc hỏng thì dùng font mặc định của pygame."""
    path = FONTS_DIR / name
    if not path.is_file() or path in _broken_fonts:
        return pygame.font.Font(None, size)
    try:
        font = pygame.font.Font(path, size)
        # pygame-ce chỉ báo font hỏng lúc vẽ chữ, nên thử đo một chữ ngay tại đây
        font.size("A")
        return font
    except (pygame.error, OSError, ValueError) as err:
        _broken_fonts.add(path)
        print(f"Warning: cannot load {path}: {err}", file=sys.stderr)
        return pygame.font.Font(None, size)


def load_sound(name: str) -> pygame.mixer.Sound | None:
    """Nạp `{name}.ogg` hoặc `{name}.wav`; không nạp được hoặc không có thiết bị âm thanh thì trả None."""
    if pygame.mixer.get_init() is None:
        return None
    for path in (SOUNDS_DIR / f"{name}.ogg", SOUNDS_DIR / f"{name}.wav"):
        if not path.is_file():
            continue
        try:
            sound = pygame.mixer.Sound(path)
        except (pygame.error, OSError) as err:
            print(f"Warning: cannot load {path}: {err}", file=sys.stderr)
            continue
        sound.set_volume(settings.SOUND_VOLUME)
        return sound
    return None
