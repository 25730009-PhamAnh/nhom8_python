"""Nhân vật: chạy tại chỗ, nhảy, rơi nhanh và cúi."""

import pygame

from game.core import settings
from game.core.assets import load_frames, load_image

LEG_WIDTH = 10
LEG_LENGTH = 12


def _placeholder(width: int, height: int, legs: list[tuple[int, int]]) -> pygame.Surface:
    """Khối xám có chân, dùng khi thiếu hình. `legs` là danh sách (x, độ dài) của từng chân."""
    surface = pygame.Surface((width, height), pygame.SRCALPHA)
    body_height = height - LEG_LENGTH
    pygame.draw.rect(surface, settings.PLACEHOLDER_COLOR, (0, 0, width, body_height))
    for x, length in legs:
        pygame.draw.rect(surface, settings.PLACEHOLDER_DARK, (x, body_height, LEG_WIDTH, length))
    return surface


def _placeholder_frames() -> dict[str, list[pygame.Surface]]:
    """Các khung thay thế khi thiếu hình; lúc chạy hai chân so le nhau."""
    long_leg, short_leg = LEG_LENGTH, LEG_LENGTH // 2
    return {
        "run": [
            _placeholder(56, 72, [(10, long_leg), (36, short_leg)]),
            _placeholder(56, 72, [(10, short_leg), (36, long_leg)]),
        ],
        "jump": [_placeholder(56, 72, [(18, long_leg), (28, long_leg)])],
        "duck": [
            _placeholder(72, 44, [(14, long_leg), (48, short_leg)]),
            _placeholder(72, 44, [(14, short_leg), (48, long_leg)]),
        ],
    }


class Player(pygame.sprite.Sprite):
    """Nhân vật đứng ở PLAYER_X, chân chạm mặt đất `ground_y`."""

    def __init__(self, ground_y: int) -> None:
        super().__init__()
        fallback_frames = _placeholder_frames()
        self.frames = {
            "run": load_frames("player_run", fallback_frames["run"]),
            "jump": [load_image("player_jump.png", fallback_frames["jump"][0])],
            "duck": load_frames("player_duck", fallback_frames["duck"]),
        }
        # Tính một lần, để so va chạm theo pixel không phải tạo mask mới mỗi khung
        self.masks = {
            pose: [pygame.mask.from_surface(frame) for frame in frames] for pose, frames in self.frames.items()
        }

        self.ground_y = ground_y
        self.reset()

    def reset(self) -> None:
        """Về trạng thái lúc mới vào game."""
        # px/giây. Nhân vật không tự đi ngang: mặt đất và chướng ngại vật trôi theo số này
        self.speed = settings.PLAYER_SPEED
        self.position = pygame.math.Vector2(settings.PLAYER_X, self.ground_y)  # toạ độ midbottom
        self.velocity = pygame.math.Vector2(0, 0)
        self.land()

    def land(self) -> None:
        """Đặt nhân vật đứng trên mặt đất, giữ nguyên tốc độ chạy."""
        self.position.y = self.ground_y
        self.velocity.y = 0
        self.on_ground = True
        self.ducking = False
        self._animation_ms = 0.0
        self._show_frame("run", 0)

    def _show_frame(self, pose: str, frame_index: int) -> None:
        """Đổi sang một khung hình của dáng `pose`, đặt ở vị trí hiện tại."""
        self.image = self.frames[pose][frame_index]
        self.mask = self.masks[pose][frame_index]
        self.rect = self.image.get_rect(midbottom=(round(self.position.x), round(self.position.y)))

    def visible_heights(self) -> tuple[int, int]:
        """(đứng, cúi): chiều cao phần có hình, tính từ mặt đất.

        `đứng` lấy khung thấp nhất, `cúi` lấy khung cao nhất, để chướng ngại vật đặt giữa hai số này thì
        đứng chắc chắn đụng, cúi chắc chắn lọt.
        """

        def visible_height(frame: pygame.Surface) -> int:
            visible_rects = pygame.mask.from_surface(frame).get_bounding_rects()
            if not visible_rects:
                return 0
            return frame.get_height() - min(rect.top for rect in visible_rects)

        standing_height = min(visible_height(frame) for frame in self.frames["run"])
        ducking_height = max(visible_height(frame) for frame in self.frames["duck"])
        return standing_height, ducking_height

    def jump(self) -> bool:
        """Bật nhảy khi đang đứng trên đất và không cúi. Trả True nếu nhảy được."""
        if not self.on_ground:
            return False
        # Đọc lại phím ↓, để nhả ↓ và bấm Space trong cùng một khung vẫn nhảy được
        self.ducking = pygame.key.get_pressed()[pygame.K_DOWN]
        if self.ducking:
            return False
        self.velocity.y = -settings.JUMP_SPEED
        self.on_ground = False
        return True

    def update(self, delta_time: float) -> None:
        """Đọc phím đang giữ, tính rơi/nhảy, rồi chọn khung hình."""
        keys = pygame.key.get_pressed()
        holding_jump = keys[pygame.K_SPACE] or keys[pygame.K_UP]
        holding_down = keys[pygame.K_DOWN]

        if not self.on_ground:
            self._move_in_air(delta_time, holding_jump, holding_down)
        # Không dùng else: vừa chạm đất trong khung này thì cúi được ngay
        if self.on_ground:
            self.ducking = holding_down

        if not self.on_ground:
            pose = "jump"
        elif self.ducking:
            pose = "duck"
        else:
            pose = "run"
        self._animation_ms += delta_time * 1000
        frame_index = int(self._animation_ms // settings.ANIMATION_FRAME_MS) % len(self.frames[pose])
        self._show_frame(pose, frame_index)

    def _move_in_air(self, delta_time: float, holding_jump: bool, holding_down: bool) -> None:
        """Bay lên hoặc rơi xuống một đoạn, chạm mặt đất thì dừng."""
        if holding_down:
            self.velocity.y = max(self.velocity.y, settings.FAST_FALL_SPEED)
        # Thả phím sớm thì nhảy thấp hơn
        if not holding_jump and self.velocity.y < -settings.JUMP_CUT_SPEED:
            self.velocity.y = -settings.JUMP_CUT_SPEED
        self.velocity.y += settings.GRAVITY * delta_time
        self.position.y += self.velocity.y * delta_time
        if self.position.y >= self.ground_y:
            self.position.y = self.ground_y
            self.velocity.y = 0
            self.on_ground = True
