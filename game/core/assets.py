"""Nạp hình từ assets/images, thiếu hoặc hỏng thì trả về hình thay thế."""

import sys
from pathlib import Path

import pygame

# Tính từ vị trí file này nên chạy game từ thư mục nào cũng tìm được hình
IMAGES_DIR = Path(__file__).resolve().parents[2] / "assets" / "images"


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
