"""Vòng lặp game: nhận phím, cập nhật và vẽ 60 khung mỗi giây."""

import pygame

from game.core import settings
from game.core.ground import Ground
from game.core.player import Player

# Thứ tự lớp vẽ: số lớn vẽ sau, nằm trên
LAYER_GROUND = 0
LAYER_OBSTACLES = 1  # để dành cho chướng ngại vật (Core 2)
LAYER_PLAYER = 2


class Game:
    """Cửa sổ game và vòng lặp chính."""

    def __init__(self) -> None:
        pygame.init()
        self.screen = pygame.display.set_mode((settings.WIDTH, settings.HEIGHT))
        pygame.display.set_caption(settings.TITLE)
        self.clock = pygame.time.Clock()

        self.ground = Ground(settings.GROUND_Y, settings.SCROLL_SPEED)
        self.all_sprites = pygame.sprite.LayeredUpdates()
        self.all_sprites.add(self.ground, layer=LAYER_GROUND)
        self.player = Player(settings.GROUND_Y)
        self.all_sprites.add(self.player, layer=LAYER_PLAYER)

        self.running = True

    def handle_events(self) -> None:
        """Xử lý sự kiện trong hàng đợi của pygame."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                # Tạm thời: Esc thoát game. Core 8 sẽ làm Esc theo spec mục 3.
                self.running = False
            elif event.type == pygame.KEYDOWN and event.key in (pygame.K_SPACE, pygame.K_UP):
                # Chỉ lúc vừa bấm mới bắt đầu nhảy; pygame mặc định không lặp phím
                # nên giữ Space không nhảy liên tục. Giữ lâu cao hơn: xem Player.update.
                self.player.jump()

    def update(self, dt: float) -> None:
        """Cập nhật mọi sprite, `dt` tính bằng giây."""
        self.all_sprites.update(dt)

    def draw(self) -> None:
        """Vẽ nền và mọi sprite theo thứ tự lớp rồi đưa lên màn hình."""
        self.screen.fill(settings.BACKGROUND)
        self.all_sprites.draw(self.screen)
        pygame.display.flip()

    def run(self) -> None:
        """Chạy vòng lặp cho tới khi thoát rồi đóng pygame."""
        while self.running:
            # Giới hạn dt để một khung bị khựng lâu không làm nhân vật nhảy cóc
            dt = min(self.clock.tick(settings.FPS) / 1000, settings.MAX_DT)
            self.handle_events()
            self.update(dt)
            self.draw()
        pygame.quit()
