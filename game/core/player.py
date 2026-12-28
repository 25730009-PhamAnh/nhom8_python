"""Nhân vật: chạy tại chỗ, nhảy (giữ lâu nhảy cao hơn), rơi nhanh và cúi."""

import pygame

from game.core import settings
from game.core.assets import load_frames, load_image

LEG_WIDTH = 10
LEG_LENGTH = 12


def _placeholder(width: int, height: int, legs: list[tuple[int, int]]) -> pygame.Surface:
    """Khối xám có chân, dùng khi thiếu hình.

    `legs` là danh sách (x, độ dài) của từng chân, chân mọc từ đáy thân xuống.
    """
    surface = pygame.Surface((width, height), pygame.SRCALPHA)
    body_height = height - LEG_LENGTH
    pygame.draw.rect(surface, settings.PLACEHOLDER_COLOR, (0, 0, width, body_height))
    for x, length in legs:
        pygame.draw.rect(surface, settings.PLACEHOLDER_DARK, (x, body_height, LEG_WIDTH, length))
    return surface


def _placeholder_frames() -> dict[str, list[pygame.Surface]]:
    """Khung thay thế: đứng 56×72, cúi 72×44; khi chạy hai chân so le nhau."""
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
        fallback = _placeholder_frames()
        self.frames = {
            "run": load_frames("player_run", fallback["run"]),
            "jump": [load_image("player_jump.png", fallback["jump"][0])],
            "duck": load_frames("player_duck", fallback["duck"]),
        }
        # Mask (phần có hình) của từng khung, cùng khoá và thứ tự với frames. Tính một lần ở đây để
        # va chạm so theo pixel (collide_mask) dùng luôn self.mask, không tạo mask mới mỗi khung
        self.masks = {name: [pygame.mask.from_surface(frame) for frame in frames] for name, frames in self.frames.items()}

        self.ground_y = ground_y
        self.reset()

    def reset(self) -> None:
        """Về trạng thái lúc mới vào game: đứng trên mặt đất ở PLAYER_X, không nhảy, không cúi, tốc độ gốc.

        Dùng khi dọn cảnh (Game.reset_scene) để giữ nguyên object thay vì tạo Player mới.
        """
        # Tốc độ chạy (px/giây), Game gán lại theo số Game Manager gửi. Nhân vật không tự đi ngang: mặt đất và
        # chướng ngại vật đọc số này để trôi sang trái, nên chạy nhanh hơn thì mọi thứ trôi nhanh hơn.
        self.speed = settings.PLAYER_SPEED
        self.pos = pygame.math.Vector2(settings.PLAYER_X, self.ground_y)  # toạ độ midbottom
        self.velocity = pygame.math.Vector2(0, 0)
        self.on_ground = True
        self.ducking = False
        self._anim_ms = 0.0

        self.image = self.frames["run"][0]
        self.mask = self.masks["run"][0]
        self.rect = self.image.get_rect(midbottom=self.pos)

    def land(self) -> None:
        """Đặt nhân vật đứng trên mặt đất, giữ nguyên tốc độ chạy.

        Dùng sau khi trả lời xong (đúng, hoặc sai mà còn tim): nhân vật có thể đã đụng chướng ngại vật
        lúc đang nhảy hoặc đang cúi.
        """
        self.pos.y = self.ground_y
        self.velocity.y = 0
        self.on_ground = True
        self.ducking = False
        self._anim_ms = 0.0
        self.image = self.frames["run"][0]
        self.mask = self.masks["run"][0]
        self.rect = self.image.get_rect(midbottom=(round(self.pos.x), round(self.pos.y)))

    def visible_heights(self) -> tuple[int, int]:
        """(đứng, cúi): nhân vật cao bao nhiêu px tính từ mặt đất, chỉ đếm phần có hình.

        `đứng` lấy khung chạy thấp nhất, `cúi` lấy khung cúi cao nhất, để chướng ngại vật
        bay ngang đầu đặt giữa hai số này thì đứng chắc chắn đụng, cúi chắc chắn lọt.
        Tính từ hình thật nên nhóm đổi hình thì không phải sửa code.
        """

        def height(frame: pygame.Surface) -> int:
            rects = pygame.mask.from_surface(frame).get_bounding_rects()
            return frame.get_height() - min(rect.top for rect in rects) if rects else 0

        return min(map(height, self.frames["run"])), max(map(height, self.frames["duck"]))

    def jump(self) -> bool:
        """Bật nhảy; chỉ có tác dụng khi đang đứng trên đất và không cúi. Trả True nếu nhảy được."""
        if not self.on_ground:
            return False
        # Đọc lại phím ↓ ngay lúc này vì Game xử lý phím trước khi gọi update():
        # nhả ↓ và bấm Space trong cùng một khung thì vẫn nhảy được
        self.ducking = pygame.key.get_pressed()[pygame.K_DOWN]
        if not self.ducking:
            self.velocity.y = -settings.JUMP_SPEED
            # Rời đất ngay để lần bấm thứ hai giữa không trung không có tác dụng
            self.on_ground = False
        return not self.ducking

    def update(self, dt: float) -> None:
        """Đọc phím đang giữ, tính rơi/nhảy, rồi chọn khung hình."""
        keys = pygame.key.get_pressed()
        holding_jump = keys[pygame.K_SPACE] or keys[pygame.K_UP]
        holding_down = keys[pygame.K_DOWN]

        if self.on_ground:
            self.ducking = holding_down
        else:
            if holding_down:
                self.velocity.y = max(self.velocity.y, settings.FAST_FALL_SPEED)
            # Thả phím nhảy sớm thì cắt bớt vận tốc đi lên, nên bấm nhẹ nhảy thấp hơn giữ lâu
            if not holding_jump and self.velocity.y < -settings.JUMP_CUT_SPEED:
                self.velocity.y = -settings.JUMP_CUT_SPEED
            self.velocity.y += settings.GRAVITY * dt
            self.pos.y += self.velocity.y * dt
            if self.pos.y >= self.ground_y:
                # Kẹp chân ở mặt đất, kể cả khi dt lớn làm nhân vật lọt xuống dưới
                self.pos.y = self.ground_y
                self.velocity.y = 0
                self.on_ground = True
                self.ducking = holding_down

        if not self.on_ground:
            name = "jump"
        elif self.ducking:
            name = "duck"
        else:
            name = "run"
        self._anim_ms += dt * 1000
        index = int(self._anim_ms // settings.ANIM_FRAME_MS) % len(self.frames[name])
        self.image = self.frames[name][index]
        self.mask = self.masks[name][index]
        self.rect = self.image.get_rect(midbottom=(round(self.pos.x), round(self.pos.y)))
