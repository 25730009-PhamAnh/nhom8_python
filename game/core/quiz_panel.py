"""Bảng câu hỏi (spec mục 2): vẽ đè lên cảnh chơi đang đứng yên, phía sau phủ xám mờ.

Chỉ vẽ và cho biết chuột đang ở ô đáp án nào. Luật (đồng hồ, đúng sai) nằm ở quiz_round.py.
"""

import math
import re

import pygame

from game.core import settings
from game.core.assets import load_font
from game.core.hud import Hearts
from game.core.quiz_round import QuizPhase, QuizRound
from game.core.stats import ManagerStats

# Bố cục (px). Các hàng tính từ mép trên của bảng
_PADDING = 28  # lề trái phải trong bảng
_TITLE_Y = 12
_SUBTITLE_Y = 54
_TAGS_Y = 88
_TAGS_HEIGHT = 32
_TAGS_GAP = 12
_TIMER_Y = 132
_TIMER_HEIGHT = 18
_TIMER_LABEL_WIDTH = 64  # chỗ cho chữ "20 s" bên phải thanh thời gian
_QUESTION_Y = 160
_QUESTION_HEIGHT = 130
_CHOICES_Y = 304
_CHOICE_HEIGHT = 60
_CHOICE_GAP = 14
_KEY_SIZE = 32  # ô vuông nhỏ ghi số 1-4 ở đầu mỗi đáp án
_BORDER = 2
_HOVER_BORDER = 5


def _no_ligatures(text: str) -> str:
    """Chèn ký tự ẩn U+200C sau chữ f để font không ghép "fi", "fl", "ff" thành một nét.

    Pixelify Sans ghép chữ thì "film" trông như "Alm", người học tiếng Anh sẽ đọc sai.
    """
    return re.sub("f(?=[fil])", "f\u200c", text)


def _wrap(text: str, font: pygame.font.Font, width: int) -> list[str]:
    """Ngắt `text` thành các dòng rộng tối đa `width`, theo từ; từ dài hơn cả dòng thì ngắt giữa từ."""
    lines, line = [], ""
    for word in text.split():
        candidate = f"{line} {word}" if line else word
        if font.size(candidate)[0] <= width:
            line = candidate
            continue
        if line:
            lines.append(line)
        while font.size(word)[0] > width:
            end = 1
            while font.size(word[: end + 1])[0] <= width:
                end += 1
            lines.append(word[:end])
            word = word[end:]
        line = word
    if line:
        lines.append(line)
    return lines


def fit_text(
    text: str, fonts: list[pygame.font.Font], width: int, height: int, color: tuple[int, int, int] = settings.TEXT_COLOR
) -> list[pygame.Surface]:
    """Các dòng chữ của `text` nằm vừa trong khung `width` × `height`.

    Dùng font đầu tiên trong `fonts` (xếp từ to tới nhỏ) mà chữ vừa khung.
    Font nhỏ nhất vẫn không vừa thì cắt bớt, kết thúc bằng "...".
    """
    text = _no_ligatures(text)
    for font in fonts:
        lines = _wrap(text, font, width)
        if len(lines) * font.get_height() <= height:
            break
    else:
        lines = lines[: max(height // font.get_height(), 1)]
        last = lines[-1]
        while last and font.size(last + "...")[0] > width:
            last = last[:-1]
        lines[-1] = last + "..."
    return [font.render(line, True, color) for line in lines]


class QuizPanel:
    """Vẽ bảng câu hỏi từ QuizRound, số tim lấy từ ManagerStats.

    Phải tạo sau pygame.display.set_mode() vì nạp hình có convert_alpha().
    """

    def __init__(self, stats: ManagerStats) -> None:
        self.stats = stats
        self.big_font = load_font(settings.FONT_FILE, settings.QUIZ_BIG_FONT_SIZE)
        self.small_font = load_font(settings.FONT_FILE, settings.QUIZ_SMALL_FONT_SIZE)
        self.hearts = Hearts()
        self._overlay = pygame.Surface((settings.WIDTH, settings.HEIGHT), pygame.SRCALPHA)
        self._overlay.fill(settings.QUIZ_OVERLAY)

        self.rect = pygame.Rect(settings.QUIZ_RECT)
        inner = self.rect.inflate(-2 * _PADDING, 0)
        self._timer_rect = pygame.Rect(
            inner.left, self.rect.top + _TIMER_Y, inner.width - _TIMER_LABEL_WIDTH, _TIMER_HEIGHT
        )
        self._question_rect = pygame.Rect(inner.left, self.rect.top + _QUESTION_Y, inner.width, _QUESTION_HEIGHT)
        # 4 ô đáp án xếp 2×2: ô 1, 2 ở hàng trên, ô 3, 4 ở hàng dưới
        width = (inner.width - _CHOICE_GAP) // 2
        self.choice_rects = [
            pygame.Rect(
                inner.left + column * (width + _CHOICE_GAP),
                self.rect.top + _CHOICES_Y + row * (_CHOICE_HEIGHT + _CHOICE_GAP),
                width,
                _CHOICE_HEIGHT,
            )
            for row in range(2)
            for column in range(2)
        ]

    def choice_at(self, pos: tuple[int, int]) -> int | None:
        """Ô đáp án (đếm từ 0) chứa điểm `pos`, None nếu không ở ô nào."""
        for index, rect in enumerate(self.choice_rects):
            if rect.collidepoint(pos):
                return index
        return None

    def draw(self, surface: pygame.Surface, quiz_round: QuizRound, mouse_pos: tuple[int, int]) -> None:
        """Vẽ lớp xám rồi bảng câu hỏi. Đang chờ Game Manager thì chỉ có lớp xám."""
        surface.blit(self._overlay, (0, 0))
        if quiz_round.phase is QuizPhase.WAITING:
            return
        pygame.draw.rect(surface, settings.BACKGROUND, self.rect, border_radius=12)
        pygame.draw.rect(surface, settings.TEXT_COLOR, self.rect, width=4, border_radius=12)

        title = "CORRECT!" if quiz_round.phase is QuizPhase.RIGHT else "DIDN'T SEE THAT COMING?"
        self._draw_centered(surface, self.big_font.render(title, True, settings.TEXT_COLOR), _TITLE_Y)
        subtitle = "Answer correctly to keep your heart"
        if quiz_round.question.death is not None:
            subtitle = f"Death #{quiz_round.question.death} · {subtitle}"
        self._draw_centered(surface, self.small_font.render(subtitle, True, settings.TEXT_COLOR), _SUBTITLE_Y)

        self._draw_tags(surface, quiz_round.question)
        self._draw_timer(surface, quiz_round)
        self._draw_lines(
            surface,
            fit_text(quiz_round.question.text, [self.big_font, self.small_font], *self._question_rect.size),
            self._question_rect,
            centered=True,
        )
        self._draw_choices(surface, quiz_round, mouse_pos)

    def _draw_centered(self, surface: pygame.Surface, image: pygame.Surface, y: int) -> None:
        """Vẽ một dòng canh giữa bảng, mép trên cách mép trên của bảng `y` px."""
        surface.blit(image, image.get_rect(midtop=(self.rect.centerx, self.rect.top + y)))

    def _draw_lines(
        self, surface: pygame.Surface, lines: list[pygame.Surface], area: pygame.Rect, centered: bool = False
    ) -> None:
        """Vẽ các dòng chữ trong `area`, canh giữa theo chiều dọc; theo chiều ngang thì canh giữa hoặc canh trái."""
        y = area.centery - sum(line.get_height() for line in lines) // 2
        for line in lines:
            surface.blit(line, (area.centerx - line.get_width() // 2 if centered else area.left, y))
            y += line.get_height()

    def _draw_tags(self, surface: pygame.Surface, question) -> None:
        """Hàng nhãn loại, nhãn cấp độ và tim, cả hàng canh giữa bảng."""
        labels = []
        for text in (question.topic.upper(), question.level):
            labels += fit_text(text, [self.small_font], 300, self.small_font.get_height())
        # Đọc cặp một lần: luồng của bus có thể ghi cặp mới giữa chừng
        lives = self.stats.lives
        widths = [label.get_width() + 2 * _TAGS_GAP for label in labels]
        if lives is not None:
            widths.append(_TAGS_GAP + self.hearts.width(lives[1]))
        x = self.rect.centerx - (sum(widths) + _TAGS_GAP * (len(widths) - 1)) // 2
        y = self.rect.top + _TAGS_Y
        for label, width in zip(labels, widths):
            tag = pygame.Rect(x, y, width, _TAGS_HEIGHT)
            pygame.draw.rect(surface, settings.TEXT_COLOR, tag, width=_BORDER, border_radius=8)
            surface.blit(label, label.get_rect(center=tag.center))
            x += width + _TAGS_GAP
        if lives is not None:
            self.hearts.draw(surface, lives, (x + _TAGS_GAP, y))

    def _draw_timer(self, surface: pygame.Surface, quiz_round: QuizRound) -> None:
        """Thanh thời gian ngắn dần và số giây còn lại; mấy giây cuối thì thanh nhấp nháy đậm nhạt."""
        color = settings.TEXT_COLOR
        time_left = quiz_round.time_left
        if quiz_round.phase is QuizPhase.ANSWERING and time_left <= settings.TIMER_BLINK_FROM:
            if int(time_left / settings.BLINK_PERIOD) % 2:
                color = settings.PLACEHOLDER_COLOR
        pygame.draw.rect(surface, settings.QUIZ_TIMER_TRACK, self._timer_rect)
        bar = self._timer_rect.copy()
        bar.width = round(bar.width * time_left / quiz_round.question.answer_time)
        pygame.draw.rect(surface, color, bar)
        label = self.small_font.render(f"{math.ceil(time_left)} s", True, settings.TEXT_COLOR)
        surface.blit(label, label.get_rect(midright=(self.rect.right - _PADDING, self._timer_rect.centery)))

    def _draw_choices(self, surface: pygame.Surface, quiz_round: QuizRound, mouse_pos: tuple[int, int]) -> None:
        """4 ô đáp án. Đang trả lời: ô có chuột viền đậm. Hiện kết quả: ô đúng đảo màu, ô chọn sai nhấp nháy kèm ×."""
        question, phase = quiz_round.question, quiz_round.phase
        text_width = self.choice_rects[0].width - _KEY_SIZE - 3 * _TAGS_GAP
        text_height = _CHOICE_HEIGHT - 2 * _BORDER
        # Cả bốn đáp án dùng chung một cỡ chữ: cỡ to nếu đáp án nào cũng vừa một dòng
        one_line = all(self.big_font.size(_no_ligatures(choice))[0] <= text_width for choice in question.choices)
        font = self.big_font if one_line else self.small_font
        hovered = self.choice_at(mouse_pos) if phase is QuizPhase.ANSWERING else None
        blink_on = int(quiz_round.phase_time / settings.BLINK_PERIOD) % 2 == 0

        for index, (rect, choice) in enumerate(zip(self.choice_rects, question.choices)):
            is_wrong_pick = phase is QuizPhase.WRONG and index == quiz_round.chosen
            is_answer = phase in (QuizPhase.RIGHT, QuizPhase.WRONG) and index == question.answer
            inverted = is_answer or (is_wrong_pick and blink_on)
            text_color, fill = settings.TEXT_COLOR, settings.BACKGROUND
            if inverted:
                text_color, fill = fill, text_color
            border = _HOVER_BORDER if index == hovered else _BORDER
            pygame.draw.rect(surface, fill, rect, border_radius=8)
            pygame.draw.rect(surface, settings.TEXT_COLOR, rect, width=border, border_radius=8)

            key = pygame.Rect(0, 0, _KEY_SIZE, _KEY_SIZE)
            key.midleft = (rect.left + _TAGS_GAP, rect.centery)
            pygame.draw.rect(surface, text_color, key, width=_BORDER, border_radius=6)
            label = self.small_font.render("×" if is_wrong_pick else str(index + 1), True, text_color)
            surface.blit(label, label.get_rect(center=key.center))

            area = pygame.Rect(key.right + _TAGS_GAP, rect.top + _BORDER, text_width, text_height)
            self._draw_lines(surface, fit_text(choice, [font], *area.size, text_color), area)
