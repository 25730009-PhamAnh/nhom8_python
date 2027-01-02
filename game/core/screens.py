"""Chữ của màn hình bắt đầu và màn hình thua (Docs/3_game_spec.md mục 2)."""

import pygame

from game.core import settings
from game.core.assets import load_font
from game.core.stats import ManagerStats
from game.events.definitions import GameOver

_FIRST_LINE_Y = 60  # px, mép trên của dòng đầu tiên
_TITLE_GAP = 28  # px dưới dòng chữ to
_LINE_GAP = 14  # px giữa hai dòng chữ thường


class Screens:
    """Vẽ chữ của màn hình bắt đầu và màn hình thua, điểm cao lấy từ ManagerStats."""

    def __init__(self, stats: ManagerStats) -> None:
        self.stats = stats
        self.title_font = load_font(settings.FONT_FILE, settings.TITLE_FONT_SIZE)
        self.text_font = load_font(settings.FONT_FILE, settings.SCREEN_FONT_SIZE)
        self._overlay = pygame.Surface((settings.WIDTH, settings.HEIGHT), pygame.SRCALPHA)
        self._overlay.fill((255, 255, 255, settings.OVERLAY_ALPHA))

    def draw_start(self, surface: pygame.Surface, level: str, quiz_error: bool = False) -> None:
        """`level` là cấp đang chọn. `quiz_error`: Quiz không có câu hỏi nào nên báo lỗi thay cho lời nhắc bấm Space."""
        lines = [(self.title_font, "English Dash")]
        if quiz_error:
            lines += [(self.text_font, "NO VALID QUESTIONS"), (self.text_font, "CHECK QUIZ MANAGER AND RESTART")]
        else:
            lines.append((self.text_font, "PRESS SPACE TO START"))
        high_score = self.stats.high_scores.get(level)
        if high_score is not None:
            lines.append((self.text_font, f"BEST {high_score}"))
        self._draw_lines(surface, lines)

    def draw_game_over(self, surface: pygame.Surface, result: GameOver, level: str, show_prompt: bool) -> None:
        """Phủ lớp trắng mờ lên cảnh lúc thua rồi vẽ kết quả của lượt ở cấp `level`.

        `show_prompt`: Space đã chơi lại được.
        """
        surface.blit(self._overlay, (0, 0))
        lines = [(self.title_font, "GAME OVER"), (self.text_font, f"SCORE {result.final_score}")]
        high_score = self.stats.high_scores.get(level)
        if high_score is not None:
            lines.append((self.text_font, f"BEST {level} {high_score}"))
        if result.new_best:
            lines.append((self.text_font, "NEW BEST!"))
        if show_prompt:
            lines.append((self.text_font, "PRESS SPACE TO PLAY AGAIN"))
        self._draw_lines(surface, lines)

    def _draw_lines(self, surface: pygame.Surface, lines: list[tuple[pygame.font.Font, str]]) -> None:
        """Vẽ từng dòng canh giữa theo chiều ngang, xếp từ _FIRST_LINE_Y xuống."""
        y = _FIRST_LINE_Y
        for font, text in lines:
            line_image = font.render(text, True, settings.TEXT_COLOR)
            surface.blit(line_image, line_image.get_rect(midtop=(settings.WIDTH // 2, y)))
            y += line_image.get_height() + (_TITLE_GAP if font is self.title_font else _LINE_GAP)
