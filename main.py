"""Điểm khởi chạy của game.

Hiện chỉ mở một cửa sổ trống để kiểm tra pygame-ce đã cài đúng.
Module Game Core (issue #2) sẽ thay phần này bằng vòng lặp game thật.
"""

import pygame

WIDTH = 960
HEIGHT = 540
FPS = 60
TITLE = "nhom8_python"
BACKGROUND = (255, 255, 255)


def main() -> None:
    pygame.init()
    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption(TITLE)
    clock = pygame.time.Clock()

    running = True
    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                running = False

        screen.fill(BACKGROUND)
        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()


if __name__ == "__main__":
    main()
