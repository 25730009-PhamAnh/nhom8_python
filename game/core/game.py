"""Vòng lặp game: nhận phím, cập nhật và vẽ 60 khung mỗi giây."""

from enum import Enum, auto

import pygame

from game.core import settings
from game.core.ground import Ground
from game.core.hud import Hud
from game.core.obstacle import ObstaclePool, ObstacleSpawner, load_obstacle_images
from game.core.obstacle_data import load_obstacle_data
from game.core.player import Player
from game.core.stats import ManagerStats
from game.events import Channel, EventBus
from game.events.definitions import PlayerHitObstacle


class GameState(Enum):
    """Trạng thái của cảnh chơi.

    Core 8 thêm màn hình bắt đầu và màn hình thua (START, GAME_OVER); Core 5 thêm câu hỏi và đếm ngược.
    """

    RUNNING = auto()  # đang chạy


class Game:
    """Cửa sổ game và vòng lặp chính."""

    def __init__(self, bus: EventBus) -> None:
        # Bus chung của cả game. Spawner dùng bus để xin và nhận pattern, Game gửi PlayerHitObstacle,
        # ManagerStats nhận số của Game Manager; các issue sau dùng thêm.
        # Handler chạy trên luồng của channel chứ không phải vòng lặp game,
        # nên chỉ ghi lại giá trị, không gọi pygame.
        self.bus = bus

        pygame.init()
        self.screen = pygame.display.set_mode((settings.WIDTH, settings.HEIGHT))
        pygame.display.set_caption(settings.TITLE)
        self.clock = pygame.time.Clock()

        # Số mới nhất Game Manager gửi về (tim, điểm, cấp độ, điểm cao). HUD tạo sau set_mode vì có nạp hình
        self.stats = ManagerStats(bus)
        self.hud = Hud(self.stats)

        # Tạo nhân vật trước vì mặt đất trôi theo tốc độ của nhân vật;
        # thứ tự vẽ vẫn do lớp (layer) quyết định
        self.player = Player(settings.GROUND_Y)
        self.ground = Ground(settings.GROUND_Y, self.player)
        self.all_sprites = pygame.sprite.LayeredUpdates()
        self.all_sprites.add(self.ground, layer=settings.LAYER_GROUND)
        self.all_sprites.add(self.player, layer=settings.LAYER_PLAYER)

        # Chướng ngại vật nằm trong cả all_sprites (để cập nhật và vẽ) lẫn obstacles (để update() tính
        # va chạm theo pixel bằng collide_mask).
        catalog, patterns = load_obstacle_data()
        self.obstacles = pygame.sprite.Group()
        self.obstacle_pool = ObstaclePool(self.player)
        self.spawner = ObstacleSpawner(
            catalog,
            patterns,
            load_obstacle_images(catalog),
            self.obstacle_pool,
            (self.all_sprites, self.obstacles),
            settings.GROUND_Y,
            self.player,
            self.bus,
        )

        self.state = GameState.RUNNING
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

    def restart(self) -> None:
        """Chơi lại từ đầu: dọn mọi chướng ngại vật, đặt lại nhân vật và spawner rồi chạy tiếp.

        Giữ nguyên các object (không tạo Player, spawner hay Game mới) vì spawner đã đăng ký
        handler trên bus. Core 8 dùng lại hàm này cho "PRESS SPACE TO PLAY AGAIN".
        """
        self._clear_obstacles()
        self.player.reset()
        self.spawner.reset()
        self.state = GameState.RUNNING

    def _clear_obstacles(self) -> None:
        """Dọn mọi chướng ngại vật trên màn hình và trả chúng về pool."""
        # kill() trả chướng ngại vật về pool; Group.empty() thì không. sprites() trả về một bản sao
        # nên vừa duyệt vừa kill() được
        for obstacle in self.obstacles.sprites():
            obstacle.kill()

    def update(self, dt: float) -> None:
        """Cập nhật mọi sprite, sinh chướng ngại vật mới rồi kiểm tra va chạm, `dt` tính bằng giây.

        Đụng thì gửi PlayerHitObstacle lên Channel.CORE, dọn hết chướng ngại vật, bỏ phần còn lại của
        pattern đang sinh rồi chạy tiếp (tạm tới Core 5). Nhân vật giữ nguyên: đang nhảy thì cứ rơi xuống.
        Đã dọn hết nên khung sau không đụng lại: mỗi lần đụng gửi đúng một event.
        Core không tự trừ tim: Game Manager nghe PlayerHitObstacle và quyết định.
        """
        self.all_sprites.update(dt)
        # Sinh sau khi cập nhật: chướng ngại vật mới đã được tính sẵn đoạn trôi trong khung này
        self.spawner.update(dt)
        # Kiểm tra sau cùng, theo vị trí đã cập nhật của khung này. So theo pixel (mask)
        # chứ không theo rect, nếu không thì cúi vẫn bị tính là đụng chướng ngại vật bay ngang đầu
        if pygame.sprite.spritecollideany(self.player, self.obstacles, pygame.sprite.collide_mask):
            self.bus.send(Channel.CORE, PlayerHitObstacle())
            self._clear_obstacles()
            self.spawner.drop_current_pattern()

    def draw(self) -> None:
        """Vẽ nền, mọi sprite theo thứ tự lớp, HUD đè lên trên rồi đưa lên màn hình."""
        self.screen.fill(settings.BACKGROUND)
        self.all_sprites.draw(self.screen)
        if self.state is GameState.RUNNING:
            self.hud.draw(self.screen)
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
