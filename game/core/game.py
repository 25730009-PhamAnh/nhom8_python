"""Vòng lặp game: nhận phím, cập nhật và vẽ 60 khung mỗi giây; màn hình bắt đầu, lượt chơi và màn hình thua."""

from enum import Enum, auto

import pygame

from game.core import settings
from game.core.ground import Ground
from game.core.hud import Hud
from game.core.obstacle import ObstaclePool, ObstacleSpawner, load_obstacle_images
from game.core.obstacle_data import load_obstacle_data
from game.core.player import Player
from game.core.screens import Screens
from game.core.stats import ManagerStats
from game.events import Channel, EventBus
from game.events.definitions import OutOfLives, PlayerHitObstacle, RunStarted


class GameState(Enum):
    """Trạng thái của game. Core 5 sẽ thêm câu hỏi và đếm ngược.

    Ở START và GAME_OVER cảnh chơi đứng yên: không cập nhật sprite và spawner nên spawner không xin pattern.
    """

    START = auto()  # màn hình bắt đầu, lúc mới mở game
    RUNNING = auto()  # đang chơi
    GAME_OVER = auto()  # màn hình thua, cảnh lúc thua đứng yên phía sau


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

        # Số mới nhất Game Manager gửi về (tim, điểm, cấp độ, điểm cao, kết quả thua).
        # HUD và hai màn hình tạo sau set_mode vì có nạp hình và font
        self.stats = ManagerStats(bus)
        self.hud = Hud(self.stats)
        self.screens = Screens(self.stats)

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

        self.state = GameState.START
        self.game_over: OutOfLives | None = None  # kết quả đang hiện ở màn hình thua
        self.game_over_time = 0.0  # số giây từ lúc vào GAME_OVER, để chờ GAME_OVER_INPUT_DELAY
        self.running = True

    def handle_events(self) -> None:
        """Xử lý sự kiện trong hàng đợi của pygame, theo trạng thái (spec mục 3).

        | | Space | ↑ | Esc |
        |---|---|---|---|
        | START | bắt đầu lượt | không làm gì | thoát game |
        | RUNNING | nhảy | nhảy | về START |
        | GAME_OVER | bắt đầu lượt, sau GAME_OVER_INPUT_DELAY giây | không làm gì | về START |

        Nút đóng cửa sổ thoát game ở mọi trạng thái.
        """
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type != pygame.KEYDOWN:
                continue
            elif event.key == pygame.K_ESCAPE:
                if self.state is GameState.START:
                    self.running = False
                else:
                    self.go_to_start()
            elif self.state is GameState.RUNNING and event.key in (pygame.K_SPACE, pygame.K_UP):
                # Chỉ lúc vừa bấm mới bắt đầu nhảy; pygame mặc định không lặp phím
                # nên giữ Space không nhảy liên tục. Giữ lâu cao hơn: xem Player.update.
                self.player.jump()
            elif event.key == pygame.K_SPACE:
                # Ở màn hình thua phải chờ một chút: đụng xong nhân vật vẫn chạy tiếp, nên một cú bấm nhảy
                # hơi trễ sau lần đụng cuối sẽ bị tính là chơi lại khi người chơi chưa kịp xem kết quả.
                #
                # Hỏi rõ GAME_OVER: game_over_time còn giữ số của lần thua trước, trạng thái khác
                # (Core 5 thêm câu hỏi, đếm ngược) mà lọt vào đây thì không được bắt đầu lượt mới
                waited = self.game_over_time >= settings.GAME_OVER_INPUT_DELAY
                if self.state is GameState.START or (self.state is GameState.GAME_OVER and waited):
                    self.start_run()

    def reset_scene(self) -> None:
        """Dọn cảnh về như lúc mới mở game: dọn chướng ngại vật, đặt lại nhân vật và spawner.

        Không đổi trạng thái, không gửi event. Giữ nguyên các object (không tạo Player, spawner hay
        Game mới) vì spawner và ManagerStats đã đăng ký handler trên bus.
        """
        self._clear_obstacles()
        self.player.reset()
        self.spawner.reset()

    def start_run(self) -> None:
        """Bắt đầu lượt mới (Space ở START hoặc GAME_OVER): dọn cảnh, báo Game Manager rồi chạy.

        Manager nhận RunStarted thì đặt lại số của lượt mới và gửi về (tim, điểm, cấp độ, điểm cao).
        """
        self.reset_scene()
        # Quên số và kết quả thua của lượt trước, để lượt mới không hiện số cũ hay bị kết thúc nhầm
        self.stats.start_run()
        self.bus.send(Channel.CORE, RunStarted())
        self.state = GameState.RUNNING

    def go_to_start(self) -> None:
        """Về màn hình bắt đầu (Esc ở RUNNING hoặc GAME_OVER). Không gửi event nào cho Game Manager.

        Lượt bị bỏ dở cũng không sao: lượt sau bắt đầu bằng RunStarted và Manager đặt lại số.
        """
        self.reset_scene()
        self.state = GameState.START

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

        Thua cũng do Manager quyết định: handler OutOfLives chỉ ghi lại kết quả, ở đây mới chuyển sang
        GAME_OVER, và chỉ khi đang RUNNING. Ở trạng thái khác thì bỏ kết quả đó (ví dụ vừa bấm Esc về START).
        """
        result = self.stats.take_out_of_lives()
        if self.state is GameState.GAME_OVER:
            self.game_over_time += dt
            return
        if self.state is not GameState.RUNNING:
            return
        if result is not None:
            self.state = GameState.GAME_OVER
            self.game_over = result
            self.game_over_time = 0.0
            return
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
        """Vẽ nền, mọi sprite theo thứ tự lớp, rồi HUD hoặc chữ của màn hình đang hiện, rồi đưa lên màn hình."""
        self.screen.fill(settings.BACKGROUND)
        self.all_sprites.draw(self.screen)
        if self.state is GameState.RUNNING:
            self.hud.draw(self.screen)
        elif self.state is GameState.START:
            self.screens.draw_start(self.screen)
        elif self.state is GameState.GAME_OVER:
            show_prompt = self.game_over_time >= settings.GAME_OVER_INPUT_DELAY
            self.screens.draw_game_over(self.screen, self.game_over, show_prompt)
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
