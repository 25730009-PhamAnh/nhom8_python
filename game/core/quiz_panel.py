"""Vẽ bảng câu hỏi (Docs/3_game_spec.md mục 2). Luật (đồng hồ, đúng sai) nằm ở quiz_round.py."""

import math
import re

import pygame

from game.core import settings
from game.core.assets import load_font
from game.core.hud import Hearts
from game.core.quiz_round import QuizPhase, QuizRound
from game.core.stats import ManagerStats
from game.events.definitions import ShowQuiz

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
    """Chèn ký tự ẩn U+200C để font không ghép "fi", "fl", "ff" thành một nét ("film" trông như "Alm")."""
    return re.sub("f(?=[fil])", "f\u200c", text)


def _wrap_text(text: str, font: pygame.font.Font, width: int) -> list[str]:
    """Ngắt `text` thành các dòng rộng tối đa `width`; từ dài hơn cả dòng thì ngắt giữa từ."""

    def fits(candidate: str) -> bool:
        return font.size(candidate)[0] <= width

    lines, current_line = [], ""
    for word in text.split():
        longer_line = f"{current_line} {word}" if current_line else word
        if fits(longer_line):
            current_line = longer_line
            continue
        if current_line:
            lines.append(current_line)
        while not fits(word):
            cut_index = 1
            while fits(word[: cut_index + 1]):
                cut_index += 1
            lines.append(word[:cut_index])
            word = word[cut_index:]
        current_line = word
    if current_line:
        lines.append(current_line)
    return lines


def _add_ellipsis(line: str, font: pygame.font.Font, width: int) -> str:
    """Thêm "..." vào cuối dòng, bớt chữ cho vừa `width`."""
    while line and font.size(line + "...")[0] > width:
        line = line[:-1]
    return line + "..."


def fit_text(
    text: str, fonts: list[pygame.font.Font], width: int, height: int, color: tuple[int, int, int] = settings.TEXT_COLOR
) -> list[pygame.Surface]:
    """Các dòng chữ của `text` vừa khung `width` × `height`.

    Dùng font đầu tiên trong `fonts` (xếp từ to tới nhỏ) mà vừa; không font nào vừa thì cắt bớt, thêm "...".
    """
    text = _no_ligatures(text)
    for font in fonts:
        lines = _wrap_text(text, font, width)
        if len(lines) * font.get_height() <= height:
            break
    else:  # không font nào vừa: `font` và `lines` đang là của font nhỏ nhất
        max_lines = max(height // font.get_height(), 1)
        lines = lines[:max_lines]
        lines[-1] = _add_ellipsis(lines[-1], font, width)
    return [font.render(line, True, color) for line in lines]


class QuizPanel:
    """Vẽ bảng câu hỏi từ QuizRound, số tim lấy từ ManagerStats."""

    def __init__(self, stats: ManagerStats) -> None:
        self.stats = stats
        self.big_font = load_font(settings.FONT_FILE, settings.QUIZ_BIG_FONT_SIZE)
        self.small_font = load_font(settings.FONT_FILE, settings.QUIZ_SMALL_FONT_SIZE)
        self.hearts = Hearts()
        self._overlay = pygame.Surface((settings.WIDTH, settings.HEIGHT), pygame.SRCALPHA)
        self._overlay.fill(settings.QUIZ_OVERLAY)

        self.rect = pygame.Rect(settings.QUIZ_RECT)
        content_rect = self.rect.inflate(-2 * _PADDING, 0)
        self._timer_rect = pygame.Rect(
            content_rect.left, self.rect.top + _TIMER_Y, content_rect.width - _TIMER_LABEL_WIDTH, _TIMER_HEIGHT
        )
        self._question_rect = pygame.Rect(
            content_rect.left, self.rect.top + _QUESTION_Y, content_rect.width, _QUESTION_HEIGHT
        )
        # 4 ô đáp án xếp 2×2: ô 1, 2 ở hàng trên, ô 3, 4 ở hàng dưới
        choice_width = (content_rect.width - _CHOICE_GAP) // 2
        self.choice_rects = [
            pygame.Rect(
                content_rect.left + column * (choice_width + _CHOICE_GAP),
                self.rect.top + _CHOICES_Y + row * (_CHOICE_HEIGHT + _CHOICE_GAP),
                choice_width,
                _CHOICE_HEIGHT,
            )
            for row in range(2)
            for column in range(2)
        ]
        # Ba khoảng _TAGS_GAP: trước ô số, giữa ô số và chữ, sau chữ
        self._choice_text_size = (choice_width - _KEY_SIZE - 3 * _TAGS_GAP, _CHOICE_HEIGHT - 2 * _BORDER)

    def choice_at(self, position: tuple[int, int]) -> int | None:
        """Ô đáp án (đếm từ 0) chứa điểm `position`, None nếu không ở ô nào."""
        for index, rect in enumerate(self.choice_rects):
            if rect.collidepoint(position):
                return index
        return None

    def draw(self, surface: pygame.Surface, quiz_round: QuizRound, mouse_position: tuple[int, int]) -> None:
        """Vẽ lớp xám rồi bảng câu hỏi. Đang chờ Game Manager thì chỉ có lớp xám."""
        surface.blit(self._overlay, (0, 0))
        if quiz_round.phase is QuizPhase.WAITING:
            return
        pygame.draw.rect(surface, settings.BACKGROUND, self.rect, border_radius=12)
        pygame.draw.rect(surface, settings.TEXT_COLOR, self.rect, width=4, border_radius=12)

        question = quiz_round.question
        title = "CORRECT!" if quiz_round.phase is QuizPhase.RIGHT else "DIDN'T SEE THAT COMING?"
        self._draw_centered(surface, self.big_font.render(title, True, settings.TEXT_COLOR), _TITLE_Y)
        subtitle = "Answer correctly to keep your heart"
        if question.death is not None:
            subtitle = f"Death #{question.death} · {subtitle}"
        self._draw_centered(surface, self.small_font.render(subtitle, True, settings.TEXT_COLOR), _SUBTITLE_Y)

        self._draw_tags(surface, question)
        self._draw_timer(surface, quiz_round)
        question_lines = fit_text(question.text, [self.big_font, self.small_font], *self._question_rect.size)
        self._draw_lines(surface, question_lines, self._question_rect, centered=True)
        self._draw_choices(surface, quiz_round, mouse_position)

    def _draw_centered(self, surface: pygame.Surface, image: pygame.Surface, y: int) -> None:
        """Vẽ một dòng canh giữa, cách mép trên của bảng `y` px."""
        surface.blit(image, image.get_rect(midtop=(self.rect.centerx, self.rect.top + y)))

    def _draw_lines(
        self, surface: pygame.Surface, lines: list[pygame.Surface], area: pygame.Rect, centered: bool = False
    ) -> None:
        """Vẽ các dòng chữ, canh giữa `area` theo chiều dọc."""
        y = area.centery - sum(line.get_height() for line in lines) // 2
        for line in lines:
            x = area.centerx - line.get_width() // 2 if centered else area.left
            surface.blit(line, (x, y))
            y += line.get_height()

    def _draw_tags(self, surface: pygame.Surface, question: ShowQuiz) -> None:
        """Hàng nhãn loại, nhãn cấp độ và tim."""
        labels = []
        for text in (question.topic.upper(), question.level):
            labels += fit_text(text, [self.small_font], 300, self.small_font.get_height())
        # Đọc cặp một lần: luồng của bus có thể ghi cặp mới giữa chừng
        lives = self.stats.lives
        widths = [label.get_width() + 2 * _TAGS_GAP for label in labels]
        if lives is not None:
            _, max_lives = lives
            widths.append(_TAGS_GAP + self.hearts.width(max_lives))
        row_width = sum(widths) + _TAGS_GAP * (len(widths) - 1)
        x = self.rect.centerx - row_width // 2
        y = self.rect.top + _TAGS_Y
        for label, width in zip(labels, widths):
            tag_rect = pygame.Rect(x, y, width, _TAGS_HEIGHT)
            pygame.draw.rect(surface, settings.TEXT_COLOR, tag_rect, width=_BORDER, border_radius=8)
            surface.blit(label, label.get_rect(center=tag_rect.center))
            x += width + _TAGS_GAP
        if lives is not None:
            self.hearts.draw(surface, lives, (x + _TAGS_GAP, y))

    def _draw_timer(self, surface: pygame.Surface, quiz_round: QuizRound) -> None:
        """Thanh thời gian và số giây còn lại; mấy giây cuối thì nhấp nháy."""
        color = settings.TEXT_COLOR
        time_left = quiz_round.time_left
        if quiz_round.phase is QuizPhase.ANSWERING and time_left <= settings.TIMER_BLINK_FROM:
            if int(time_left / settings.BLINK_PERIOD) % 2:
                color = settings.PLACEHOLDER_COLOR
        pygame.draw.rect(surface, settings.QUIZ_TIMER_TRACK, self._timer_rect)
        bar_rect = self._timer_rect.copy()
        bar_rect.width = round(bar_rect.width * time_left / quiz_round.question.answer_time)
        pygame.draw.rect(surface, color, bar_rect)
        label = self.small_font.render(f"{math.ceil(time_left)} s", True, settings.TEXT_COLOR)
        surface.blit(label, label.get_rect(midright=(self.rect.right - _PADDING, self._timer_rect.centery)))

    def _draw_choices(self, surface: pygame.Surface, quiz_round: QuizRound, mouse_position: tuple[int, int]) -> None:
        """4 ô đáp án, dùng chung một cỡ chữ: cỡ to nếu đáp án nào cũng vừa một dòng."""
        choices = quiz_round.question.choices
        text_width = self._choice_text_size[0]
        fits_one_line = all(self.big_font.size(_no_ligatures(choice))[0] <= text_width for choice in choices)
        font = self.big_font if fits_one_line else self.small_font
        hovered_index = self.choice_at(mouse_position) if quiz_round.phase is QuizPhase.ANSWERING else None
        for choice_index in range(len(choices)):
            self._draw_choice(surface, quiz_round, choice_index, font, is_hovered=choice_index == hovered_index)

    def _draw_choice(
        self,
        surface: pygame.Surface,
        quiz_round: QuizRound,
        choice_index: int,
        font: pygame.font.Font,
        is_hovered: bool,
    ) -> None:
        """Một ô đáp án. Hiện kết quả thì ô đúng đảo màu, ô chọn sai nhấp nháy kèm ×."""
        question, phase = quiz_round.question, quiz_round.phase
        choice_rect = self.choice_rects[choice_index]
        is_wrong_pick = phase is QuizPhase.WRONG and choice_index == quiz_round.chosen_index
        is_answer = phase in (QuizPhase.RIGHT, QuizPhase.WRONG) and choice_index == question.answer
        blink_on = int(quiz_round.phase_time / settings.BLINK_PERIOD) % 2 == 0

        text_color, fill_color = settings.TEXT_COLOR, settings.BACKGROUND
        if is_answer or (is_wrong_pick and blink_on):
            text_color, fill_color = fill_color, text_color
        border_width = _HOVER_BORDER if is_hovered else _BORDER
        pygame.draw.rect(surface, fill_color, choice_rect, border_radius=8)
        pygame.draw.rect(surface, settings.TEXT_COLOR, choice_rect, width=border_width, border_radius=8)

        key_rect = pygame.Rect(0, 0, _KEY_SIZE, _KEY_SIZE)
        key_rect.midleft = (choice_rect.left + _TAGS_GAP, choice_rect.centery)
        pygame.draw.rect(surface, text_color, key_rect, width=_BORDER, border_radius=6)
        key_label = self.small_font.render("×" if is_wrong_pick else str(choice_index + 1), True, text_color)
        surface.blit(key_label, key_label.get_rect(center=key_rect.center))

        text_rect = pygame.Rect((key_rect.right + _TAGS_GAP, choice_rect.top + _BORDER), self._choice_text_size)
        text_lines = fit_text(question.choices[choice_index], [font], *text_rect.size, text_color)
        self._draw_lines(surface, text_lines, text_rect)
