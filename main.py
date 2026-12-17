"""Điểm khởi chạy của game.

Hiện chỉ mở một màn hình cơ bản có tên game để kiểm tra pygame-ce đã cài đúng.
Module Game Core (issue #2) sẽ thay phần này bằng vòng lặp game thật.
"""

import pygame

WIDTH = 960
HEIGHT = 540
FPS = 60
TITLE = "English Dash"
BACKGROUND = (255, 255, 255)
TEXT_COLOR = (0, 0, 0)
TITLE_FONT_SIZE = 72


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption(TITLE)
    clock = pygame.time.Clock()

    # Chưa có font pixel nên dùng font mặc định của pygame
    font = pygame.font.Font(None, TITLE_FONT_SIZE)
    title = font.render(TITLE, True, TEXT_COLOR)
    title_rect = title.get_rect(center=screen.get_rect().center)

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

        screen.fill(BACKGROUND)
        screen.blit(title, title_rect)
        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()


if __name__ == "__main__":
    main()
