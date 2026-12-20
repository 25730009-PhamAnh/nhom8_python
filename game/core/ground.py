"""Mặt đất cuộn sang trái liên tục, theo tốc độ chạy của nhân vật."""

import pygame

from game.core import settings
from game.core.assets import load_image
from game.core.player import Player


def _placeholder_tile() -> pygame.Surface:
    """Ô mặt đất thay thế: một đường xám đậm ở trên và vài vạch ngắn bên dưới."""
    tile = pygame.Surface((120, 24), pygame.SRCALPHA)
    pygame.draw.rect(tile, settings.PLACEHOLDER_DARK, (0, 0, 120, 2))
    for x, y, w in ((10, 8, 14), (52, 14, 8), (88, 10, 18)):
        pygame.draw.rect(tile, settings.PLACEHOLDER_COLOR, (x, y, w, 2))
    return tile


class Ground(pygame.sprite.Sprite):
    """Một dải ô mặt đất lát ngang, cuộn sang trái và quay vòng theo bề rộng một ô."""

    def __init__(self, top_y: int, player: Player) -> None:
        super().__init__()
        self.player = player  # nhân vật đứng yên, mặt đất trôi ngược lại với tốc độ của nhân vật
        tile = load_image("ground.png", _placeholder_tile())
        self._tile_width = tile.get_width()

        # Lát thêm một ô ngoài mép phải để khi lùi sang trái vẫn phủ kín màn hình
        tiles = settings.WIDTH // self._tile_width + 2
        self.image = pygame.Surface((tiles * self._tile_width, tile.get_height()), pygame.SRCALPHA)
        for i in range(tiles):
            self.image.blit(tile, (i * self._tile_width, 0))

        self._top_y = top_y
        self._offset = 0.0
        self.rect = self.image.get_rect(topleft=(0, top_y))

    def update(self, dt: float) -> None:
        """Cuộn sang trái `player.speed * dt` px; lùi đủ một ô thì quay về, nhìn không thấy chỗ nối."""
        self._offset = (self._offset + self.player.speed * dt) % self._tile_width
        self.rect.topleft = (-round(self._offset), self._top_y)
