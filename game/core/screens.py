"""Chữ của màn hình bắt đầu và màn hình thua (Docs/3_game_spec.md mục 2)."""

import pygame

from game.core import settings
from game.core.assets import load_font
from game.core.stats import ManagerStats
from game.events.definitions import GameOver

_FIRST_LINE_Y = 60  # px, mép trên của dòng đầu tiên
_TITLE_GAP = 28  # px dưới dòng chữ to
_LINE_GAP = 14  # px giữa hai dòng chữ thường
# Hàng chọn cấp: mũi tên và các cấp nằm trong các ô rộng bằng nhau, nên đổi cấp thì chữ không xê dịch
_LEVEL_CELL_WIDTH = 84
_LEVEL_BOX_PADDING = (10, 2)  # px từ chữ tới khung của cấp đang chọn
_LEVEL_BOX_BORDER = 3
_MAX_VISIBLE_LEVELS = settings.WIDTH // _LEVEL_CELL_WIDTH - 2  # trừ hai ô mũi tên


def visible_levels(levels: tuple[str, ...], selected_level: str, max_count: int) -> tuple[str, ...]:
    """Tối đa `max_count` cấp liền nhau để vẽ, cấp đang chọn nằm giữa nếu hai bên còn đủ cấp."""
    first = levels.index(selected_level) - max_count // 2
    first = max(min(first, len(levels) - max_count), 0)
    return levels[first : first + max_count]


class Screens:
    """Vẽ chữ của màn hình bắt đầu và màn hình thua, điểm cao lấy từ ManagerStats."""

    def __init__(self, stats: ManagerStats) -> None:
        self.stats = stats
        self.title_font = load_font(settings.FONT_FILE, settings.TITLE_FONT_SIZE)
        self.text_font = load_font(settings.FONT_FILE, settings.SCREEN_FONT_SIZE)
        self._overlay = pygame.Surface((settings.WIDTH, settings.HEIGHT), pygame.SRCALPHA)
        self._overlay.fill((255, 255, 255, settings.OVERLAY_ALPHA))

    def draw_start(
        self, surface: pygame.Surface, levels: tuple[str, ...], selected_level: str | None, quiz_error: bool = False
    ) -> None:
        """`levels` rỗng (Game Manager chưa gửi) thì chỉ vẽ tên game.

        `quiz_error`: Quiz không có câu hỏi nào nên chỉ báo lỗi, không cho chọn cấp.
        """
        y = self._draw_lines(surface, [(self.title_font, "English Dash")], _FIRST_LINE_Y)
        if quiz_error:
            lines = [(self.text_font, "NO VALID QUESTIONS"), (self.text_font, "CHECK QUIZ MANAGER AND RESTART")]
        elif not levels:
            lines = []
        else:
            y = self._draw_levels(surface, levels, selected_level, y)
            lines = [(self.text_font, "PRESS SPACE TO START")]
            high_score = self.stats.high_scores.get(selected_level)
            if high_score is not None:
                lines.insert(0, (self.text_font, f"BEST {high_score}"))
        self._draw_lines(surface, lines, y)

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
        self._draw_lines(surface, lines, _FIRST_LINE_Y)

    def _draw_levels(self, surface: pygame.Surface, levels: tuple[str, ...], selected_level: str, y: int) -> int:
        """Vẽ hàng `<  A1  A2  B1  B2  C1  >` từ `y`, cấp đang chọn có khung. Trả về y của dòng kế tiếp.

        Mũi tên ở đầu không đi tiếp được nữa thì vẽ nhạt.
        """
        row = ("<", *visible_levels(levels, selected_level, _MAX_VISIBLE_LEVELS), ">")
        faded_arrows = []
        if selected_level == levels[0]:
            faded_arrows.append("<")
        if selected_level == levels[-1]:
            faded_arrows.append(">")
        first_center_x = settings.WIDTH // 2 - _LEVEL_CELL_WIDTH * (len(row) - 1) // 2
        for index, text in enumerate(row):
            color = settings.PLACEHOLDER_COLOR if text in faded_arrows else settings.TEXT_COLOR
            image = self.text_font.render(text, True, color)
            rect = image.get_rect(midtop=(first_center_x + index * _LEVEL_CELL_WIDTH, y))
            surface.blit(image, rect)
            if text == selected_level:
                padding_x, padding_y = _LEVEL_BOX_PADDING
                box = rect.inflate(2 * padding_x, 2 * padding_y)
                pygame.draw.rect(surface, settings.TEXT_COLOR, box, _LEVEL_BOX_BORDER)
        return y + self.text_font.get_height() + _LINE_GAP

    def _draw_lines(self, surface: pygame.Surface, lines: list[tuple[pygame.font.Font, str]], y: int) -> int:
        """Vẽ từng dòng canh giữa theo chiều ngang, xếp từ `y` xuống. Trả về y của dòng kế tiếp."""
        for font, text in lines:
            line_image = font.render(text, True, settings.TEXT_COLOR)
            surface.blit(line_image, line_image.get_rect(midtop=(settings.WIDTH // 2, y)))
            y += line_image.get_height() + (_TITLE_GAP if font is self.title_font else _LINE_GAP)
        return y
