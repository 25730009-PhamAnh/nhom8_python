"""HUD lúc đang chơi: tim bên trái, `LV`, `BEST`, `SCORE` bên phải (Docs/3_game_spec.md mục 2)."""

import math

import pygame

from game.core import settings
from game.core.assets import load_font, load_image
from game.core.score import RunScore
from game.core.stats import ManagerStats


def _heart_points(width: int, height: int) -> list[tuple[float, float]]:
    """Các điểm trên viền một hình trái tim vừa khung `width` × `height`."""
    points = []
    for i in range(48):
        t = 2 * math.pi * i / 48
        # x chạy từ -16 tới 16, y chạy từ -17 (mũi nhọn) tới khoảng 12; dời y lên 2,5 cho cân giữa khung
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        points.append((width / 2 + x * (width - 2) / 34, height / 2 - (y + 2.5) * (height - 2) / 31))
    return points


def _placeholder_heart(filled: bool) -> pygame.Surface:
    """Tim vẽ thay khi thiếu hình: tim đầy tô kín, tim rỗng chỉ có viền."""
    surface = pygame.Surface(settings.HEART_SIZE, pygame.SRCALPHA)
    points = _heart_points(*settings.HEART_SIZE)
    if filled:
        pygame.draw.polygon(surface, settings.PLACEHOLDER_DARK, points)
    else:
        pygame.draw.polygon(surface, settings.PLACEHOLDER_COLOR, points, width=3)
    return surface


class Hearts:
    """Hàng tim, HUD và bảng câu hỏi dùng chung."""

    def __init__(self) -> None:
        self._full = load_image("heart_full.png", _placeholder_heart(filled=True))
        self._empty = load_image("heart_empty.png", _placeholder_heart(filled=False))

    def width(self, max_lives: int) -> int:
        """Bề rộng (px) của hàng có `max_lives` tim."""
        return max_lives * (settings.HEART_SIZE[0] + settings.HEART_GAP) - settings.HEART_GAP

    def draw(self, surface: pygame.Surface, lives: tuple[int, int], topleft: tuple[int, int]) -> None:
        """Vẽ cặp `(lives, max_lives)`: tim đầy trước, tim rỗng sau."""
        count, max_lives = lives
        full = min(max(count, 0), max_lives)
        for i in range(max_lives):
            image = self._full if i < full else self._empty
            surface.blit(image, (topleft[0] + i * (settings.HEART_SIZE[0] + settings.HEART_GAP), topleft[1]))


class Hud:
    """Vẽ HUD. Số nào Game Manager chưa gửi thì bỏ phần đó."""

    def __init__(self, stats: ManagerStats, score: RunScore) -> None:
        self.stats = stats
        self.score = score
        self.font = load_font(settings.FONT_FILE, settings.HUD_FONT_SIZE)
        self.hearts = Hearts()

    def draw(self, surface: pygame.Surface) -> None:
        # Đọc cặp một lần: luồng của bus có thể ghi cặp mới giữa chừng
        lives = self.stats.lives
        if lives is not None:
            self.hearts.draw(surface, lives, (settings.HUD_MARGIN, settings.HUD_MARGIN))

        level, high_score = self.stats.level, self.stats.high_score
        parts = []
        if level is not None:
            parts.append(f"LV {level}")
        if high_score is not None:
            parts.append(f"BEST {high_score}")
        parts.append("SCORE ")
        score = str(self.score.value)
        # Chừa chỗ như thể chữ số nào cũng rộng bằng "0", để LV và BEST đứng yên khi điểm tăng
        score_left = settings.WIDTH - settings.HUD_MARGIN - self.font.size("0" * len(score))[0]
        middle = settings.HUD_MARGIN + settings.HEART_SIZE[1] // 2
        labels = self.font.render("   ".join(parts), True, settings.TEXT_COLOR)
        surface.blit(labels, labels.get_rect(midright=(score_left, middle)))
        number = self.font.render(score, True, settings.TEXT_COLOR)
        surface.blit(number, number.get_rect(midleft=(score_left, middle)))
