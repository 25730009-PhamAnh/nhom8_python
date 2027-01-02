"""Kiểm tra một pattern có né được không, bằng đúng nhân vật, hình và cách tính va chạm của game."""

from collections import defaultdict
from functools import lru_cache
from unittest import mock

import pygame

from game.core import settings
from game.core.obstacle import ObstaclePool, ObstacleSpawner, load_obstacle_images
from game.core.obstacle_data import load_obstacle_data
from game.core.player import Player
from game.events.definitions import Pattern
from tests.fake_bus import FakeBus

_FRAME_TIME = 1 / settings.FPS
# Bấm sớm hay muộn chừng này giây vẫn phải né được
_TIME_SHIFTS = (-0.05, -0.025, 0.0, 0.025, 0.05)
# Phải về mặt đất trước khi chướng ngại vật đầu của pattern kế tiếp tới nơi chừng này giây
_LANDING_TIME = 0.25

# Trạng thái của nhân vật: RUN, DUCK, hoặc (kiểu nhảy, khung thứ mấy của cú nhảy)
RUN, DUCK = "run", "duck"
State = str | tuple[int, int]


def _merged_mask(masks: list[pygame.mask.Mask]) -> pygame.mask.Mask:
    """Hợp các khung của một hình động: đụng khung nào cũng tính là đụng."""
    merged = pygame.mask.Mask(masks[0].get_size())
    for mask in masks:
        merged.draw(mask, (0, 0))
    return merged


class DodgeChecker:
    """Cho một người chơi giả thử mọi cách chạy, cúi và nhảy qua pattern.

    Người chơi giả chỉ nhảy theo hai kiểu, giữ phím tới lúc chạm đất hoặc chỉ chạm phím, và không dùng rơi
    nhanh. Né được theo cách này thì người chơi thật cũng né được.
    """

    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_mode((settings.WIDTH, settings.HEIGHT))
        player = Player(settings.GROUND_Y)
        catalog = load_obstacle_data()
        images = load_obstacle_images(catalog)
        self._spawner = ObstacleSpawner(
            catalog, images, ObstaclePool(player), (), settings.GROUND_Y, player, FakeBus()
        )
        self._player_rect = player.rect.copy()
        self._player_masks = {pose: _merged_mask(masks) for pose, masks in player.masks.items()}
        self._obstacle_masks = {
            obstacle_id: _merged_mask([pygame.mask.from_surface(frame) for frame in frames])
            for obstacle_id, frames in images.items()
        }
        self._jumps = (self._record_jump(player, hold=True), self._record_jump(player, hold=False))
        self._overlaps = lru_cache(maxsize=None)(self._find_overlap)

    @staticmethod
    def _record_jump(player: Player, hold: bool) -> list[int]:
        """Mép trên của nhân vật ở từng khung của một cú nhảy, lấy từ Player thật."""
        keys = defaultdict(bool)
        tops = []
        with mock.patch("pygame.key.get_pressed", lambda: keys):
            player.reset()
            player.jump()
            keys[pygame.K_SPACE] = hold
            player.update(_FRAME_TIME)
            while not player.on_ground:
                tops.append(player.rect.top)
                player.update(_FRAME_TIME)
        return tops

    def can_dodge(self, pattern: Pattern, speed: float) -> bool:
        """True nếu có cách chạy qua cả pattern ở tốc độ `speed` (px/giây) mà không đụng gì."""
        scale = speed / settings.PLAYER_SPEED  # game giãn khoảng cách theo tốc độ
        obstacles = []  # (id, mép trên, x lúc bắt đầu)
        for item in pattern.items:
            top = round(self._spawner._bottom_for(item)) - self._obstacle_masks[item.id].get_size()[1]
            obstacles.append((item.id, top, settings.WIDTH + item.x * scale))
        next_pattern_x = settings.WIDTH + (pattern.items[-1].x + settings.PATTERN_GAP) * scale
        end_time = (next_pattern_x - settings.PLAYER_X) / speed - _LANDING_TIME

        states: set[State] = {RUN}  # mọi trạng thái còn sống ở khung này
        time = 0.0
        while time < end_time and states:
            time += _FRAME_TIME
            states = {after for state in states for after in self._next_states(state)}
            near_obstacles = self._near_obstacles(obstacles, speed, time)
            states = {
                state for state in states if not any(self._overlaps(state, *obstacle) for obstacle in near_obstacles)
            }
        return bool(states & {RUN, DUCK})

    def _next_states(self, state: State) -> list[State]:
        """Các trạng thái có thể có ở khung sau."""
        if state == RUN:
            return [RUN, DUCK, *((jump, 0) for jump in range(len(self._jumps)))]
        if state == DUCK:
            return [RUN, DUCK]
        jump, frame = state
        return [(jump, frame + 1)] if frame + 1 < len(self._jumps[jump]) else [RUN, DUCK]

    def _near_obstacles(
        self, obstacles: list[tuple[str, int, float]], speed: float, time: float
    ) -> set[tuple[str, int, int]]:
        """(id, mép trên, x) của các chướng ngại vật đang ở ngang nhân vật, tính cả lúc lệch sớm và muộn."""
        near_obstacles = set()
        for obstacle_id, top, start_x in obstacles:
            width = self._obstacle_masks[obstacle_id].get_size()[0]
            for shift in _TIME_SHIFTS:
                x = round(start_x - speed * (time + shift))
                if self._player_rect.left - width < x < self._player_rect.right:
                    near_obstacles.add((obstacle_id, top, x))
        return near_obstacles

    def _find_overlap(self, state: State, obstacle_id: str, top: int, x: int) -> bool:
        """Nhân vật ở trạng thái `state` có đụng chướng ngại vật không, so theo pixel như game."""
        if state in (RUN, DUCK):
            pose, player_top = state, self._player_rect.top
        else:
            jump, frame = state
            pose, player_top = "jump", self._jumps[jump][frame]
        offset = (x - self._player_rect.left, top - player_top)
        return self._player_masks[pose].overlap(self._obstacle_masks[obstacle_id], offset) is not None
