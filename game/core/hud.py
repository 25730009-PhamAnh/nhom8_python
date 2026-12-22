"""HUD lúc đang chơi: tim ở góc trên bên trái, `LV`, `BEST`, `SCORE` canh phải cùng hàng (spec mục 2)."""

import math

import pygame

from game.core import settings
from game.core.assets import load_font, load_image
from game.core.stats import ManagerStats


def _heart_points(width: int, height: int) -> list[tuple[float, float]]:
    """Các điểm trên viền một hình trái tim vừa khung `width` × `height` (đường cong trái tim quen thuộc)."""
    points = []
    for i in range(48):
        t = 2 * math.pi * i / 48
        # x chạy từ -16 tới 16, y chạy từ -17 (mũi nhọn) tới khoảng 12; dời y lên 2,5 cho cân giữa khung
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        points.append((width / 2 + x * (width - 2) / 34, height / 2 - (y + 2.5) * (height - 2) / 31))
    return points


def _placeholder_heart(filled: bool) -> pygame.Surface:
    """Tim vẽ thay khi thiếu hình: tim đầy tô PLACEHOLDER_DARK, tim rỗng chỉ có viền PLACEHOLDER_COLOR."""
    surface = pygame.Surface(settings.HEART_SIZE, pygame.SRCALPHA)
    points = _heart_points(*settings.HEART_SIZE)
    if filled:
        pygame.draw.polygon(surface, settings.PLACEHOLDER_DARK, points)
    else:
        pygame.draw.polygon(surface, settings.PLACEHOLDER_COLOR, points, width=3)
    return surface


class Hud:
    """Vẽ HUD từ số mới nhất trong ManagerStats. Số nào chưa có thì bỏ phần đó.

    Phải tạo sau pygame.display.set_mode() vì nạp hình có convert_alpha().
    """

    def __init__(self, stats: ManagerStats) -> None:
        self.stats = stats
        self.font = load_font(settings.FONT_FILE, settings.HUD_FONT_SIZE)
        self.heart_full = load_image("heart_full.png", _placeholder_heart(filled=True))
        self.heart_empty = load_image("heart_empty.png", _placeholder_heart(filled=False))

    def draw(self, surface: pygame.Surface) -> None:
        """Vẽ hàng tim rồi dòng chữ `LV ...   BEST ...   SCORE ...` lên `surface`."""
        heart_width, heart_height = settings.HEART_SIZE
        # Đọc cặp một lần: luồng của bus có thể ghi cặp mới giữa chừng
        lives = self.stats.lives
        if lives is not None:
            count, max_lives = lives
            # Manager gửi số tim ngoài khoảng 0..max_lives thì kẹp lại cho nằm trong khoảng
            full = min(max(count, 0), max_lives)
            for i in range(max_lives):
                image = self.heart_full if i < full else self.heart_empty
                surface.blit(image, (settings.HUD_MARGIN + i * (heart_width + settings.HEART_GAP), settings.HUD_MARGIN))

        level, high_score, score = self.stats.level, self.stats.high_score, self.stats.score
        parts = []
        if level is not None:
            parts.append(f"LV {level}")
        if high_score is not None:
            parts.append(f"BEST {high_score}")
        if score is not None:
            parts.append(f"SCORE {score}")
        if not parts:
            return
        text = self.font.render("   ".join(parts), True, settings.TEXT_COLOR)
        # Mép phải cách mép màn hình HUD_MARGIN, canh giữa theo chiều dọc với hàng tim
        rect = text.get_rect(midright=(settings.WIDTH - settings.HUD_MARGIN, settings.HUD_MARGIN + heart_height // 2))
        surface.blit(text, rect)
