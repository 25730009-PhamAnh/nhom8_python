"""Chữ của màn hình bắt đầu, màn hình thua (spec mục 2) và số đếm ngược, vẽ đè lên cảnh chơi đang đứng yên."""

import pygame

from game.core import settings
from game.core.assets import load_font
from game.core.stats import ManagerStats
from game.events.definitions import GameOver

_TOP = 60  # px, mép trên của dòng đầu tiên; các dòng xếp từ trên xuống nên dòng mới hiện thêm không đẩy dòng cũ
_TITLE_GAP = 28  # px dưới dòng chữ to
_LINE_GAP = 14  # px giữa hai dòng chữ thường


class Screens:
    """Vẽ chữ của màn hình bắt đầu, màn hình thua và số đếm ngược, số lấy từ ManagerStats.

    Phải tạo sau pygame.display.set_mode().
    """

    def __init__(self, stats: ManagerStats) -> None:
        self.stats = stats
        self.title_font = load_font(settings.FONT_FILE, settings.TITLE_FONT_SIZE)
        self.text_font = load_font(settings.FONT_FILE, settings.SCREEN_FONT_SIZE)
        self.countdown_font = load_font(settings.FONT_FILE, settings.COUNTDOWN_FONT_SIZE)
        self._overlay = pygame.Surface((settings.WIDTH, settings.HEIGHT), pygame.SRCALPHA)
        self._overlay.fill((255, 255, 255, settings.OVERLAY_ALPHA))

    def draw_start(self, surface: pygame.Surface, quiz_error: bool = False) -> None:
        """Tên game, lời nhắc bấm Space, và điểm cao nếu Manager đã gửi.

        `quiz_error` là Quiz không có câu hỏi nào: không chơi được nên báo lỗi thay cho lời nhắc.
        """
        lines = [(self.title_font, "English Dash")]
        if quiz_error:
            lines += [(self.text_font, "NO VALID QUESTIONS"), (self.text_font, "CHECK THE QUESTION FILE")]
        else:
            lines.append((self.text_font, "PRESS SPACE TO START"))
        high_score = self.stats.high_score
        if high_score is not None:
            lines.append((self.text_font, f"BEST {high_score}"))
        self._draw_lines(surface, lines)

    def draw_game_over(self, surface: pygame.Surface, result: GameOver, show_prompt: bool) -> None:
        """Phủ lớp trắng mờ lên cảnh lúc thua rồi vẽ kết quả.

        `show_prompt` là đã hết khoảng chờ GAME_OVER_INPUT_DELAY, tức là Space đã chơi lại được.
        """
        surface.blit(self._overlay, (0, 0))
        lines = [(self.title_font, "GAME OVER"), (self.text_font, f"SCORE {result.final_score}")]
        high_score = self.stats.high_score
        if high_score is not None:
            lines.append((self.text_font, f"BEST {high_score}"))
        if result.new_best:
            lines.append((self.text_font, "NEW BEST!"))
        if show_prompt:
            lines.append((self.text_font, "PRESS SPACE TO PLAY AGAIN"))
        self._draw_lines(surface, lines)

    def draw_countdown(self, surface: pygame.Surface, number: int) -> None:
        """Số đếm ngược to ở giữa màn hình, trước khi chạy tiếp."""
        image = self.countdown_font.render(str(number), True, settings.TEXT_COLOR)
        surface.blit(image, image.get_rect(center=(settings.WIDTH // 2, settings.HEIGHT // 2)))

    def _draw_lines(self, surface: pygame.Surface, lines: list[tuple[pygame.font.Font, str]]) -> None:
        """Vẽ từng dòng canh giữa theo chiều ngang, xếp từ _TOP xuống, phía trên mặt đất."""
        y = _TOP
        for font, text in lines:
            image = font.render(text, True, settings.TEXT_COLOR)
            surface.blit(image, image.get_rect(midtop=(settings.WIDTH // 2, y)))
            y += image.get_height() + (_TITLE_GAP if font is self.title_font else _LINE_GAP)
