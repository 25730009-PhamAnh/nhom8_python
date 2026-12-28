"""Chướng ngại vật: object pool, nạp hình và sinh theo hàng đợi pattern."""

import sys
from collections import deque

import pygame

from game.core import settings
from game.core.assets import load_image
from game.core.obstacle_data import ObstacleDef, check_pattern
from game.core.player import Player
from game.events import Channel, EventBus
from game.events.definitions import Pattern, PatternItem, PatternRequested, PatternsAdded


def _warn(message: str) -> None:
    print(f"Warning: {message}", file=sys.stderr)


class ObstaclePool:
    """Giữ các Obstacle đang rảnh để dùng lại."""

    def __init__(self, player: Player) -> None:
        self._player = player
        self._free: list[Obstacle] = []
        self.created = 0  # để kiểm tra pool có dùng lại thật không

    def acquire(self) -> "Obstacle":
        """Lấy một Obstacle rảnh, hết thì tạo mới. Nhớ gọi reset() trước khi dùng."""
        if self._free:
            return self._free.pop()
        self.created += 1
        return Obstacle(self, self._player)

    def release(self, obstacle: "Obstacle") -> None:
        """Nhận lại một Obstacle; Obstacle.kill() tự gọi hàm này."""
        self._free.append(obstacle)


class Obstacle(pygame.sprite.Sprite):
    """Một chướng ngại vật, dưới đất hay bay đều dùng chung class này."""

    def __init__(self, pool: ObstaclePool, player: Player) -> None:
        super().__init__()
        # LayeredUpdates đọc _layer lúc thêm sprite vào group nên phải đặt trước khi add
        self._layer = settings.LAYER_OBSTACLES
        self._pool = pool
        self.player = player
        self.frames: list[pygame.Surface] = []
        self.masks: list[pygame.mask.Mask] = []  # mask của từng khung, cùng thứ tự với frames
        self.x = 0.0  # mép trái, toạ độ màn hình
        self.bottom = 0.0  # đáy hình, toạ độ màn hình
        self._anim_ms = 0.0

    def reset(self, frames: list[pygame.Surface], masks: list[pygame.mask.Mask], x: float, bottom: float) -> None:
        """Gán hình, mask và vị trí mới để dùng lại object."""
        # Mọi chướng ngại vật cùng id dùng chung hai list này
        self.frames = frames
        self.masks = masks
        self.x = x
        self.bottom = bottom
        self._anim_ms = 0.0
        self._place()

    def update(self, dt: float) -> None:
        """Trôi sang trái theo tốc độ của nhân vật; ra khỏi mép trái thì kill()."""
        self.x -= self.player.speed * dt
        self._anim_ms += dt * 1000
        self._place()
        if self.rect.right < 0:
            self.kill()

    def kill(self) -> None:
        """Gỡ khỏi mọi group rồi trả về pool. Gọi hai lần cũng chỉ trả về một lần."""
        if self.alive():
            super().kill()
            self._pool.release(self)

    def _place(self) -> None:
        """Chọn khung hình theo thời gian rồi đặt đúng vị trí."""
        index = int(self._anim_ms // settings.OBSTACLE_ANIM_MS) % len(self.frames)
        self.image = self.frames[index]
        self.mask = self.masks[index]
        self.rect = self.image.get_rect(bottomleft=(round(self.x), round(self.bottom)))


class ObstacleSpawner:
    """Sinh chướng ngại vật ngay ngoài mép phải màn hình, theo hàng đợi pattern Game Manager gửi.

    Hàng đợi trống thì gửi `PatternRequested`; vẫn trống thì cứ PATTERN_REQUEST_RETRY giây gửi lại.

    `_cursor` là quãng đường từ đầu pattern hiện tại, luôn tăng theo tốc độ gốc, còn chướng ngại vật trôi theo
    `player.speed`. Nhờ vậy chạy nhanh hơn thì khoảng cách tự giãn ra, thời gian để né vẫn như lúc thiết kế.
    """

    def __init__(
        self,
        catalog: dict[str, ObstacleDef],
        images: dict[str, list[pygame.Surface]],
        pool: ObstaclePool,
        groups: tuple[pygame.sprite.AbstractGroup, ...],
        ground_y: int,
        player: Player,
        bus: EventBus,
    ) -> None:
        self._catalog = catalog
        self._images = images
        # Tính một lần lúc mở game, để so va chạm theo pixel
        self._masks = {
            obstacle_id: [pygame.mask.from_surface(frame) for frame in frames] for obstacle_id, frames in images.items()
        }
        self._pool = pool
        self._groups = groups
        self._ground_y = ground_y
        self._player = player
        self._bus = bus
        standing, ducking = player.visible_heights()
        # Đáy chướng ngại vật "head" nằm giữa đỉnh đầu lúc cúi và lúc đứng: đứng thì đụng, cúi thì lọt
        self._head_clearance = (standing + ducking) // 2
        # Luồng của bus thêm vào, vòng lặp game lấy ra: deque an toàn khi dùng từ hai luồng
        self._queue: deque[Pattern] = deque()
        self.reset()
        bus.listen(Channel.MANAGER, self._on_patterns_added)

    def reset(self) -> None:
        """Xoá hàng đợi và pattern đang sinh; khung sau xin pattern ngay."""
        self._queue.clear()
        self._pattern: Pattern | None = None  # pattern đang sinh
        self._index = 0  # chướng ngại vật kế tiếp cần sinh trong pattern hiện tại
        self._cursor = 0.0
        self._retry_in = 0.0  # còn bao nhiêu giây nữa thì được xin pattern lại

    def drop_current_pattern(self) -> None:
        """Bỏ phần còn lại của pattern đang sinh, để người chơi có một đoạn trống sau khi trả lời."""
        self._pattern = None
        self._index = 0
        # Con trỏ âm: pattern kế tiếp bắt đầu sau PATTERN_GAP px
        self._cursor = -settings.PATTERN_GAP

    def update(self, dt: float) -> None:
        """Sinh mọi chướng ngại vật đã tới lượt, rồi xin thêm pattern nếu hàng đợi trống."""
        self._cursor += settings.PLAYER_SPEED * dt
        while True:
            if self._pattern is None:
                if not self._queue:
                    # Kẹp con trỏ ở 0 để pattern tới muộn sinh ngay ở mép phải
                    self._cursor = min(self._cursor, 0.0)
                    break
                self._pattern, self._index = self._queue.popleft(), 0
            item = self._pattern.items[self._index]
            if item.x > self._cursor:
                break
            # Đoạn chướng ngại vật lẽ ra đã trôi trong khung này
            overshoot = (self._cursor - item.x) * self._player.speed / settings.PLAYER_SPEED
            obstacle = self._pool.acquire()
            obstacle.reset(
                self._images[item.id], self._masks[item.id], settings.WIDTH - overshoot, self._bottom_for(item)
            )
            obstacle.add(*self._groups)
            self._index += 1
            if self._index == len(self._pattern.items):
                # Nghỉ PATTERN_GAP rồi mới tới pattern sau. Lùi ít nhất 1 px để vòng lặp luôn dừng
                self._cursor -= max(self._pattern.items[-1].x + settings.PATTERN_GAP, 1.0)
                self._pattern = None
        # Xin ngay lúc vừa lấy pattern cuối ra, để Manager có trọn một pattern để trả lời
        if self._queue:
            self._retry_in = 0.0
        else:
            self._retry_in -= dt
            if self._retry_in <= 0:
                self._bus.send(Channel.CORE, PatternRequested())
                self._retry_in = settings.PATTERN_REQUEST_RETRY

    def _on_patterns_added(self, event: PatternsAdded) -> None:
        """Xếp các pattern đúng vào cuối hàng đợi; pattern sai thì bỏ và in cảnh báo.

        Chạy trên luồng của channel MANAGER nên không được gọi pygame.
        """
        if not isinstance(event.patterns, (list, tuple)):
            _warn("PatternsAdded from Game Manager skipped: patterns must be a tuple of Pattern")
            return
        accepted = []
        for number, pattern in enumerate(event.patterns, start=1):
            try:
                accepted.append(check_pattern(pattern, self._catalog))
            except ValueError as err:
                name = getattr(pattern, "name", "") or f"#{number}"
                _warn(f"pattern '{name}' from Game Manager skipped: {err}")
        # Thêm cả nhóm một lần để vòng lặp game thấy đủ các pattern của event cùng lúc
        self._queue.extend(accepted)

    def _bottom_for(self, item: PatternItem) -> float:
        """Toạ độ y của đáy chướng ngại vật."""
        if self._catalog[item.id].type == "ground":
            return self._ground_y
        if item.height == "low":
            return self._ground_y - settings.AIR_LOW_CLEARANCE
        return self._ground_y - self._head_clearance


def _placeholder(index: int) -> pygame.Surface:
    """Khối xám thay cho hình; khung chẵn nhạt, khung lẻ đậm để vẫn thấy đang động."""
    surface = pygame.Surface(settings.OBSTACLE_PLACEHOLDER_SIZE, pygame.SRCALPHA)
    surface.fill(settings.PLACEHOLDER_COLOR if index % 2 == 0 else settings.PLACEHOLDER_DARK)
    return surface


def load_obstacle_images(catalog: dict[str, ObstacleDef]) -> dict[str, list[pygame.Surface]]:
    """Nạp hình của mọi id trong danh mục; thiếu hình thì dùng khối xám."""
    return {
        obstacle.id: [load_image(name, _placeholder(index)) for index, name in enumerate(obstacle.frames)]
        for obstacle in catalog.values()
    }
