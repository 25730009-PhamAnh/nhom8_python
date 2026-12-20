"""Chướng ngại vật: một class chung cho mọi loại, object pool để dùng lại object, và nạp hình."""

import pygame

from game.core import settings
from game.core.assets import load_image
from game.core.obstacle_data import ObstacleDef
from game.core.player import Player


class ObstaclePool:
    """Giữ các Obstacle đang rảnh để dùng lại. Không tạo sẵn: hết object rảnh thì mới tạo."""

    def __init__(self, player: Player) -> None:
        self._player = player
        self._free: list[Obstacle] = []
        self.created = 0  # số Obstacle đã tạo từ đầu, để kiểm tra pool có dùng lại thật không

    def acquire(self) -> "Obstacle":
        """Lấy một Obstacle rảnh; pool trống thì tạo mới. Nhớ gọi reset() trước khi dùng."""
        if self._free:
            return self._free.pop()
        self.created += 1
        return Obstacle(self, self._player)

    def release(self, obstacle: "Obstacle") -> None:
        """Nhận lại một Obstacle vừa bị gỡ khỏi màn hình (Obstacle.kill() tự gọi hàm này)."""
        self._free.append(obstacle)


class Obstacle(pygame.sprite.Sprite):
    """Một chướng ngại vật, dùng chung cho cả dưới đất lẫn trên trời.

    Loại chỉ quyết định vị trí y (do nơi gọi reset() tính); mọi chướng ngại vật đều
    trôi sang trái theo tốc độ của nhân vật và chạy hình động nếu có nhiều khung.
    """

    def __init__(self, pool: ObstaclePool, player: Player) -> None:
        super().__init__()
        # LayeredUpdates đọc _layer lúc thêm sprite vào group nên phải đặt trước khi add
        self._layer = settings.LAYER_OBSTACLES
        self._pool = pool
        self.player = player
        self.frames: list[pygame.Surface] = []
        self.x = 0.0  # mép trái, toạ độ màn hình
        self.bottom = 0.0  # đáy hình, toạ độ màn hình
        self._anim_ms = 0.0

    def reset(self, frames: list[pygame.Surface], x: float, bottom: float) -> None:
        """Dùng lại object cho một chướng ngại vật mới: gán hình và vị trí, hình động chạy lại từ đầu."""
        self.frames = frames  # giữ nguyên list, mọi chướng ngại vật cùng id dùng chung một list hình
        self.x = x
        self.bottom = bottom
        self._anim_ms = 0.0
        self._place()

    def update(self, dt: float) -> None:
        """Trôi sang trái `player.speed * dt` px, đổi khung hình; ra khỏi mép trái thì kill()."""
        self.x -= self.player.speed * dt
        self._anim_ms += dt * 1000
        self._place()
        if self.rect.right < 0:
            self.kill()

    def kill(self) -> None:
        """Gỡ khỏi mọi group rồi trả về pool.

        Chỉ trả về pool khi còn nằm trong group, để gọi kill() hai lần không trả về pool hai lần.
        Muốn dọn chướng ngại vật thì gọi hàm này, không dùng Group.empty() (cách đó không trả về pool).
        """
        if self.alive():
            super().kill()
            self._pool.release(self)

    def _place(self) -> None:
        """Chọn khung hình theo thời gian rồi đặt hình theo mép trái và đáy."""
        index = int(self._anim_ms // settings.OBSTACLE_ANIM_MS) % len(self.frames)
        self.image = self.frames[index]
        self.rect = self.image.get_rect(bottomleft=(round(self.x), round(self.bottom)))


def _placeholder(index: int) -> pygame.Surface:
    """Khối xám thay cho khung hình thứ `index`; khung chẵn nhạt, khung lẻ đậm để vẫn thấy đang động."""
    surface = pygame.Surface(settings.OBSTACLE_PLACEHOLDER_SIZE, pygame.SRCALPHA)
    surface.fill(settings.PLACEHOLDER_COLOR if index % 2 == 0 else settings.PLACEHOLDER_DARK)
    return surface


def load_obstacle_images(catalog: dict[str, ObstacleDef]) -> dict[str, list[pygame.Surface]]:
    """Nạp hình của mọi id trong danh mục một lần; thiếu hình thì dùng khối xám.

    Phải gọi sau pygame.display.set_mode() vì load_image dùng convert_alpha().
    """
    return {
        obstacle.id: [load_image(name, _placeholder(index)) for index, name in enumerate(obstacle.frames)]
        for obstacle in catalog.values()
    }
