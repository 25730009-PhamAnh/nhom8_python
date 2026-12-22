"""Chướng ngại vật: một class chung cho mọi loại, object pool, nạp hình và sinh theo hàng đợi pattern."""

import random
import sys
from collections import deque

import pygame

from game.core import settings
from game.core.assets import load_image
from game.core.obstacle_data import ObstacleDef, Pattern, PatternItem, parse_pattern
from game.core.player import Player
from game.events import Channel, EventBus
from game.events.definitions import PatternRequested, PatternsAdded


def _warn(message: str) -> None:
    """In một dòng cảnh báo ra stderr (giống obstacle_data.py)."""
    print(f"Warning: {message}", file=sys.stderr)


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
        self.masks: list[pygame.mask.Mask] = []  # mask của từng khung, cùng thứ tự với frames
        self.x = 0.0  # mép trái, toạ độ màn hình
        self.bottom = 0.0  # đáy hình, toạ độ màn hình
        self._anim_ms = 0.0

    def reset(self, frames: list[pygame.Surface], masks: list[pygame.mask.Mask], x: float, bottom: float) -> None:
        """Dùng lại object cho một chướng ngại vật mới: gán hình, mask và vị trí, hình động chạy lại từ đầu."""
        # Giữ nguyên list, mọi chướng ngại vật cùng id dùng chung một list hình và một list mask
        self.frames = frames
        self.masks = masks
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
        """Chọn khung hình (và mask đi kèm) theo thời gian rồi đặt hình theo mép trái và đáy."""
        index = int(self._anim_ms // settings.OBSTACLE_ANIM_MS) % len(self.frames)
        self.image = self.frames[index]
        self.mask = self.masks[index]
        self.rect = self.image.get_rect(bottomleft=(round(self.x), round(self.bottom)))


class ObstacleSpawner:
    """Sinh chướng ngại vật theo hàng đợi pattern, ngay ngoài mép phải màn hình.

    Core chỉ làm theo lệnh: Game Manager gửi pattern qua event `PatternsAdded` trên
    `Channel.MANAGER`, spawner xếp vào cuối hàng đợi rồi sinh lần lượt. Hàng đợi trống thì
    không sinh gì (nhân vật vẫn chạy) và spawner gửi `PatternRequested` lên `Channel.CORE`;
    vẫn trống thì cứ PATTERN_REQUEST_RETRY giây xin lại. Manager trả lời hay không là quyền của Manager.

    Con trỏ `_cursor` đếm quãng đường (px ở tốc độ gốc PLAYER_SPEED) tính từ đầu pattern
    hiện tại. Nó luôn tăng theo tốc độ gốc, còn chướng ngại vật trôi theo `player.speed`,
    nên khi nhân vật chạy nhanh hơn thì khoảng cách trên màn hình tự giãn ra và thời gian
    để né vẫn y như lúc thiết kế pattern.
    """

    def __init__(
        self,
        catalog: dict[str, ObstacleDef],
        patterns: list[Pattern],
        images: dict[str, list[pygame.Surface]],
        pool: ObstaclePool,
        groups: tuple[pygame.sprite.AbstractGroup, ...],
        ground_y: int,
        player: Player,
        bus: EventBus,
    ) -> None:
        """`patterns` chỉ phần tạm `_send_stand_in_pattern` dùng tới; có Game Manager thì bỏ."""
        self._catalog = catalog
        self._patterns = patterns
        self._images = images
        # Mask của từng khung hình, tính một lần lúc mở game như hình (va chạm so theo pixel dùng tới)
        self._masks = {
            obstacle_id: [pygame.mask.from_surface(frame) for frame in frames] for obstacle_id, frames in images.items()
        }
        self._pool = pool
        self._groups = groups
        self._ground_y = ground_y
        self._player = player
        self._bus = bus
        standing, ducking = player.visible_heights()
        # Đáy chướng ngại vật "head" nằm giữa đỉnh đầu lúc cúi và lúc đứng: đứng thì đụng, cúi thì lọt.
        # Khe chỉ vài px và mọi khung nhân vật có phần trong suốt phía trên, nên va chạm (Game.update)
        # phải so theo pixel bằng collide_mask; so theo rect thì cúi vẫn bị tính là đụng.
        self._head_clearance = (standing + ducking) // 2
        # Luồng của bus thêm vào cuối, vòng lặp game lấy ra từ đầu: deque làm hai việc này an toàn
        # khi chạy ở hai luồng khác nhau
        self._queue: deque[Pattern] = deque()
        self.reset()
        bus.listen(Channel.MANAGER, self._on_patterns_added)

    def reset(self) -> None:
        """Về trạng thái lúc mới vào game: hàng đợi trống, không có pattern đang sinh, khung sau xin pattern ngay.

        Dùng khi chơi lại từ đầu (Game.restart). Giữ nguyên object để bus vẫn chỉ có một handler
        của spawner (bus không có cách bỏ handler). Pattern còn trong hàng đợi từ lượt trước bị xoá;
        pattern nào tới sau lúc xoá thì vẫn được dùng.
        """
        self._queue.clear()
        self._pattern: Pattern | None = None  # pattern đang sinh, None khi không có pattern nào
        self._index = 0  # chướng ngại vật kế tiếp cần sinh trong pattern hiện tại
        self._cursor = 0.0
        self._retry_in = 0.0  # còn bao nhiêu giây nữa thì được xin pattern lại

    def drop_current_pattern(self) -> None:
        """Bỏ phần còn lại của pattern đang sinh dở rồi nghỉ PATTERN_GAP trước pattern kế tiếp.

        Dùng khi nhân vật đụng chướng ngại vật (tạm tới Core 5); Core 5 dùng lại sau khi trả lời đúng.
        Pattern còn trong hàng đợi giữ nguyên, lịch xin pattern (`_retry_in`) cũng giữ nguyên.
        """
        self._pattern = None
        self._index = 0
        # Con trỏ âm: pattern kế tiếp bắt đầu sau PATTERN_GAP px (ở tốc độ gốc) tính từ lúc này
        self._cursor = -settings.PATTERN_GAP

    def update(self, dt: float) -> None:
        """Tăng con trỏ, sinh mọi chướng ngại vật đã tới lượt (một khung dt lớn có thể sinh nhiều cái).

        Sinh xong mà hàng đợi trống thì xin pattern.
        """
        self._cursor += settings.PLAYER_SPEED * dt
        while True:
            if self._pattern is None:
                if not self._queue:
                    # Không có pattern: kẹp con trỏ ở 0 để pattern tới muộn sinh ngay ở mép phải.
                    # Con trỏ âm (đang nghỉ PATTERN_GAP) thì giữ nguyên
                    self._cursor = min(self._cursor, 0.0)
                    break
                self._pattern, self._index = self._queue.popleft(), 0
            item = self._pattern.items[self._index]
            if item.x > self._cursor:
                break
            # Đoạn chướng ngại vật lẽ ra đã trôi trong khung này, tính theo tốc độ thật của nhân vật
            overshoot = (self._cursor - item.x) * self._player.speed / settings.PLAYER_SPEED
            obstacle = self._pool.acquire()
            obstacle.reset(
                self._images[item.id], self._masks[item.id], settings.WIDTH - overshoot, self._bottom_for(item)
            )
            obstacle.add(*self._groups)
            self._index += 1
            if self._index == len(self._pattern.items):
                # Hết pattern: nghỉ PATTERN_GAP rồi mới tới pattern sau. Lùi con trỏ ít nhất 1 px
                # để vòng lặp luôn dừng, kể cả khi ai đó đặt PATTERN_GAP = 0
                self._cursor -= max(self._pattern.items[-1].x + settings.PATTERN_GAP, 1.0)
                self._pattern = None
        # Hàng đợi trống thì xin ngay (kể cả lúc vừa lấy pattern cuối ra, để Manager có trọn một
        # pattern để trả lời); vẫn trống thì PATTERN_REQUEST_RETRY giây sau xin lại
        if self._queue:
            self._retry_in = 0.0
        else:
            self._retry_in -= dt
            if self._retry_in <= 0:
                self._request_pattern()
                self._retry_in = settings.PATTERN_REQUEST_RETRY

    def _on_patterns_added(self, event: PatternsAdded) -> None:
        """Nhận pattern từ Game Manager: kiểm tra từng cái rồi xếp các pattern đúng vào cuối hàng đợi.

        Chạy trên luồng của channel MANAGER, không phải vòng lặp game, nên không gọi pygame.
        Pattern sai thì bỏ pattern đó và in một dòng cảnh báo; các pattern đúng vẫn được xếp.
        """
        if not isinstance(event.patterns, (list, tuple)):
            _warn("PatternsAdded from Game Manager skipped: patterns must be a tuple of (name, obstacles)")
            return
        accepted = []
        for number, entry in enumerate(event.patterns, start=1):
            name = f"#{number}"
            try:
                if not isinstance(entry, (list, tuple)) or len(entry) != 2:
                    raise ValueError("not a pair (name, obstacles)")
                if isinstance(entry[0], str) and entry[0]:
                    name = entry[0]
                accepted.append(parse_pattern(name, entry[1], self._catalog))
            except ValueError as err:
                _warn(f"pattern '{name}' from Game Manager skipped: {err}")
        # Thêm cả nhóm một lần để vòng lặp game thấy đủ các pattern của event cùng lúc
        self._queue.extend(accepted)

    def _request_pattern(self) -> None:
        """Xin Game Manager gửi pattern (Manager có thể không trả lời)."""
        self._bus.send(Channel.CORE, PatternRequested())
        self._send_stand_in_pattern()  # tạm, tới khi có Game Manager: xoá dòng này và hàm đó

    def _send_stand_in_pattern(self) -> None:
        """Tạm, tới khi có Game Manager: Core tự gửi cho chính mình một pattern bốc ngẫu nhiên."""
        pattern = random.choice(self._patterns)
        obstacles = tuple(
            (item.id, item.x) if item.height is None else (item.id, item.x, item.height) for item in pattern.items
        )
        self._bus.send(Channel.MANAGER, PatternsAdded(((pattern.name, obstacles),)))

    def _bottom_for(self, item: PatternItem) -> float:
        """Toạ độ y của đáy chướng ngại vật: loại quyết định đặt trên mặt đất hay trên trời."""
        if self._catalog[item.id].type == "ground":
            return self._ground_y
        if item.height == "low":
            return self._ground_y - settings.AIR_LOW_CLEARANCE
        return self._ground_y - self._head_clearance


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
