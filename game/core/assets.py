"""Nạp hình, font và âm thanh trong assets; thiếu hoặc hỏng thì dùng hình thay thế, font mặc định hoặc im lặng."""

import sys
from pathlib import Path

import pygame

from game.core import settings

# Tính từ vị trí file này nên chạy game từ thư mục nào cũng tìm được hình
IMAGES_DIR = Path(__file__).resolve().parents[2] / "assets" / "images"
FONTS_DIR = Path(__file__).resolve().parents[2] / "assets" / "fonts"
SOUNDS_DIR = Path(__file__).resolve().parents[2] / "assets" / "sounds"

# File font đã biết là hỏng: HUD và hai màn hình cùng nạp một file với nhiều cỡ chữ,
# nhớ lại để chỉ cảnh báo một lần
_broken_fonts: set[Path] = set()


def _try_load(name: str) -> pygame.Surface | None:
    """Nạp một hình; không có file thì trả None, file hỏng thì in cảnh báo rồi trả None.

    Phải gọi sau pygame.display.set_mode() vì có convert_alpha().
    """
    path = IMAGES_DIR / name
    if not path.is_file():
        return None
    try:
        return pygame.image.load(path).convert_alpha()
    except (pygame.error, OSError) as err:
        # In ra stderr: stderr không bao giờ lỗi vì ký tự lạ, còn stdout có thể lỗi
        # khi đường dẫn có tiếng Việt mà terminal không dùng UTF-8 (vd. Windows)
        print(f"Warning: cannot load {path}: {err}", file=sys.stderr)
        return None


def load_image(name: str, fallback: pygame.Surface) -> pygame.Surface:
    """Nạp hình `name` trong IMAGES_DIR, không được thì trả `fallback`."""
    image = _try_load(name)
    return fallback if image is None else image


def load_frames(prefix: str, fallback: list[pygame.Surface]) -> list[pygame.Surface]:
    """Nạp các khung `{prefix}_1.png`, `{prefix}_2.png`... cho tới file đầu tiên không nạp được.

    Không nạp được khung nào thì trả `fallback`.
    """
    frames = []
    while (image := _try_load(f"{prefix}_{len(frames) + 1}.png")) is not None:
        frames.append(image)
    return frames or fallback


def load_font(name: str, size: int) -> pygame.font.Font:
    """Nạp font `name` trong FONTS_DIR với cỡ `size`.

    Không có file thì dùng font mặc định của pygame, không in gì (nhóm chưa chọn font).
    File hỏng thì in cảnh báo (mỗi file một lần) rồi cũng dùng font mặc định.
    """
    path = FONTS_DIR / name
    if not path.is_file() or path in _broken_fonts:
        return pygame.font.Font(None, size)
    try:
        font = pygame.font.Font(path, size)
        # pygame-ce nạp file font hỏng mà không báo lỗi, tới lúc vẽ chữ mới ném pygame.error,
        # nên thử đo một chữ ngay tại đây
        font.size("A")
        return font
    except (pygame.error, OSError, ValueError) as err:
        _broken_fonts.add(path)
        print(f"Warning: cannot load {path}: {err}", file=sys.stderr)
        return pygame.font.Font(None, size)


def load_sound(name: str) -> pygame.mixer.Sound | None:
    """Nạp `{name}.ogg` hoặc `{name}.wav` trong SOUNDS_DIR, âm lượng SOUND_VOLUME.

    File hỏng thì in cảnh báo rồi thử đuôi kế tiếp. Không nạp được file nào, hoặc không có thiết bị âm thanh,
    thì trả None.
    """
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
