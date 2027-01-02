"""HUD lúc đang chơi: tim bên trái, `LV`, `BEST`, `SCORE` bên phải (Docs/3_game_spec.md mục 2)."""

import math

import pygame

from game.core import settings
from game.core.assets import load_font, load_image
from game.core.score import RunScore
from game.core.stats import ManagerStats

_HEART_POINT_COUNT = 48  # số điểm trên viền tim, càng nhiều càng mịn


def _heart_points(width: int, height: int) -> list[tuple[float, float]]:
    """Các điểm trên viền một hình trái tim vừa khung `width` × `height`."""
    points = []
    for point_index in range(_HEART_POINT_COUNT):
        angle = 2 * math.pi * point_index / _HEART_POINT_COUNT
        # curve_x chạy từ -16 tới 16, curve_y từ -17 (mũi nhọn) tới khoảng 12; cộng 2,5 vào curve_y cho cân giữa khung
        curve_x = 16 * math.sin(angle) ** 3
        curve_y = 13 * math.cos(angle) - 5 * math.cos(2 * angle) - 2 * math.cos(3 * angle) - math.cos(4 * angle)
        point_x = width / 2 + curve_x * (width - 2) / 34
        point_y = height / 2 - (curve_y + 2.5) * (height - 2) / 31
        points.append((point_x, point_y))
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
        self._full_heart = load_image("heart_full.png", _placeholder_heart(filled=True))
        self._empty_heart = load_image("heart_empty.png", _placeholder_heart(filled=False))

    def width(self, max_lives: int) -> int:
        """Bề rộng (px) của hàng có `max_lives` tim."""
        return max_lives * (settings.HEART_SIZE[0] + settings.HEART_GAP) - settings.HEART_GAP

    def draw(self, surface: pygame.Surface, lives: tuple[int, int], topleft: tuple[int, int]) -> None:
        """Vẽ cặp `(lives, max_lives)`: tim đầy trước, tim rỗng sau."""
        current_lives, max_lives = lives
        full_count = min(max(current_lives, 0), max_lives)
        left, top = topleft
        for heart_index in range(max_lives):
            image = self._full_heart if heart_index < full_count else self._empty_heart
            surface.blit(image, (left + heart_index * (settings.HEART_SIZE[0] + settings.HEART_GAP), top))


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

        level = self.stats.level
        high_score = self.stats.high_scores.get(level)
        label_parts = []
        if level is not None:
            label_parts.append(f"LV {level}")
        if high_score is not None:
            label_parts.append(f"BEST {high_score}")
        label_parts.append("SCORE ")
        score_text = str(self.score.value)
        # Chừa chỗ như thể chữ số nào cũng rộng bằng "0", để LV và BEST đứng yên khi điểm tăng
        score_left = settings.WIDTH - settings.HUD_MARGIN - self.font.size("0" * len(score_text))[0]
        center_y = settings.HUD_MARGIN + settings.HEART_SIZE[1] // 2
        labels_image = self.font.render("   ".join(label_parts), True, settings.TEXT_COLOR)
        surface.blit(labels_image, labels_image.get_rect(midright=(score_left, center_y)))
        score_image = self.font.render(score_text, True, settings.TEXT_COLOR)
        surface.blit(score_image, score_image.get_rect(midleft=(score_left, center_y)))
