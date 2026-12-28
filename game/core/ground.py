"""Mặt đất cuộn sang trái liên tục, theo tốc độ chạy của nhân vật."""

import pygame

from game.core import settings
from game.core.assets import load_image
from game.core.player import Player


def _placeholder_tile() -> pygame.Surface:
    """Ô mặt đất thay thế khi thiếu hình."""
    tile = pygame.Surface((120, 24), pygame.SRCALPHA)
    pygame.draw.rect(tile, settings.PLACEHOLDER_DARK, (0, 0, 120, 2))
    for x, y, width in ((10, 8, 14), (52, 14, 8), (88, 10, 18)):
        pygame.draw.rect(tile, settings.PLACEHOLDER_COLOR, (x, y, width, 2))
    return tile


class Ground(pygame.sprite.Sprite):
    """Dải ô mặt đất lát ngang, cuộn sang trái."""

    def __init__(self, top_y: int, player: Player) -> None:
        super().__init__()
        self.player = player  # mặt đất trôi theo tốc độ của nhân vật
        tile = load_image("ground.png", _placeholder_tile())
        self._tile_width = tile.get_width()

        # Lát thêm một ô ngoài mép phải để khi lùi sang trái vẫn phủ kín màn hình
        tile_count = settings.WIDTH // self._tile_width + 2
        self.image = pygame.Surface((tile_count * self._tile_width, tile.get_height()), pygame.SRCALPHA)
        for tile_index in range(tile_count):
            self.image.blit(tile, (tile_index * self._tile_width, 0))

        self._top_y = top_y
        self._offset = 0.0
        self.rect = self.image.get_rect(topleft=(0, top_y))

    def update(self, delta_time: float) -> None:
        """Cuộn sang trái; lùi đủ một ô thì quay về nên không thấy chỗ nối."""
        self._offset = (self._offset + self.player.speed * delta_time) % self._tile_width
        self.rect.topleft = (-round(self._offset), self._top_y)
