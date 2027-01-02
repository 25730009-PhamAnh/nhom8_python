"""Vòng lặp game: nhận phím, cập nhật và vẽ 60 khung mỗi giây."""

from enum import Enum, auto

import pygame

from game.core import settings
from game.core.ground import Ground
from game.core.hud import Hud
from game.core.obstacle import ObstaclePool, ObstacleSpawner, load_obstacle_images
from game.core.obstacle_data import load_obstacle_data
from game.core.player import Player
from game.core.quiz_panel import QuizPanel
from game.core.quiz_round import QuizPhase, QuizRound
from game.core.score import RunScore
from game.core.screens import Screens
from game.core.sounds import Sound, SoundPlayer
from game.core.stats import ManagerStats
from game.events import Channel, EventBus
from game.events.definitions import GameOver, PlayerHit, RunStarted


class GameState(Enum):
    """Trạng thái của game. Chỉ ở RUNNING cảnh chơi mới chuyển động."""

    START = auto()  # màn hình bắt đầu
    RUNNING = auto()  # đang chơi
    QUIZ = auto()  # bảng câu hỏi hiện đè lên cảnh chơi
    GAME_OVER = auto()  # màn hình thua


# Phím chọn đáp án -> ô (đếm từ 0)
_CHOICE_KEYS = {
    pygame.K_1: 0,
    pygame.K_2: 1,
    pygame.K_3: 2,
    pygame.K_4: 3,
    pygame.K_KP1: 0,
    pygame.K_KP2: 1,
    pygame.K_KP3: 2,
    pygame.K_KP4: 3,
}

# Phím đổi cấp ở màn hình bắt đầu -> số bậc thay đổi
_LEVEL_KEYS = {pygame.K_LEFT: -1, pygame.K_RIGHT: 1}


class Game:
    """Cửa sổ game và vòng lặp chính."""

    def __init__(self, bus: EventBus) -> None:
        self.bus = bus

        pygame.init()
        self.screen = pygame.display.set_mode((settings.WIDTH, settings.HEIGHT))
        pygame.display.set_caption(settings.TITLE)
        self.clock = pygame.time.Clock()
        self.sounds = SoundPlayer()

        self.stats = ManagerStats(bus)
        self.score = RunScore(bus, self.stats)
        # Phải tạo sau set_mode vì có nạp hình
        self.hud = Hud(self.stats, self.score)
        self.screens = Screens(self.stats)

        self.quiz_round = QuizRound(bus, self._play_answer_sound)
        self.quiz_panel = QuizPanel(self.stats)

        self.player = Player(settings.GROUND_Y)
        self.ground = Ground(settings.GROUND_Y, self.player)
        self.all_sprites = pygame.sprite.LayeredUpdates()
        self.all_sprites.add(self.ground, layer=settings.LAYER_GROUND)
        self.all_sprites.add(self.player, layer=settings.LAYER_PLAYER)

        # Chướng ngại vật nằm trong cả all_sprites (để cập nhật và vẽ) lẫn obstacles (để tính va chạm)
        catalog = load_obstacle_data()
        self.obstacles = pygame.sprite.Group()
        self.obstacle_pool = ObstaclePool(self.player)
        self.spawner = ObstacleSpawner(
            catalog,
            load_obstacle_images(catalog),
            self.obstacle_pool,
            (self.all_sprites, self.obstacles),
            settings.GROUND_Y,
            self.player,
            self.bus,
        )

        self.state = GameState.START
        self.levels: tuple[str, ...] = ()  # các cấp ở màn hình bắt đầu; rỗng khi Game Manager chưa gửi
        self.selected_level: str | None = None  # cấp của lượt đang chơi hoặc sắp chơi
        self.game_over: GameOver | None = None  # kết quả đang hiện ở màn hình thua
        self.game_over_time = 0.0  # số giây từ lúc vào GAME_OVER
        self.running = True

    def handle_events(self) -> None:
        """Xử lý phím và chuột theo trạng thái (bảng phím: Docs/3_game_spec.md mục 3)."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if self.state is GameState.QUIZ and event.button == pygame.BUTTON_LEFT:
                    self._choose_answer(self.quiz_panel.choice_at(event.pos))
            elif event.type == pygame.KEYDOWN:
                self._handle_key(event.key)

    def _handle_key(self, key: int) -> None:
        if key == pygame.K_ESCAPE:
            if self.state is GameState.START:
                self.running = False
            else:
                self.go_to_start()
        elif self.state is GameState.RUNNING:
            if key in (pygame.K_SPACE, pygame.K_UP) and self.player.jump():
                self.sounds.play(Sound.JUMP)
        elif self.state is GameState.QUIZ:
            self._choose_answer(_CHOICE_KEYS.get(key))
        elif self.state is GameState.START:
            if self.stats.quiz_error or not self.levels:
                return  # không có câu hỏi nào, hoặc chưa có danh sách cấp, thì không chơi được
            if key == pygame.K_SPACE:
                self.start_run()
            elif key in _LEVEL_KEYS:
                self._change_level(_LEVEL_KEYS[key])
        elif key == pygame.K_SPACE and self._can_play_again():  # màn hình thua
            self.start_run()

    def _change_level(self, step: int) -> None:
        """Chọn cấp dễ hơn (-1) hoặc khó hơn (1); tới cấp đầu hoặc cấp cuối thì đứng yên."""
        level_index = self.levels.index(self.selected_level) + step
        self.selected_level = self.levels[min(max(level_index, 0), len(self.levels) - 1)]

    def _update_levels(self) -> None:
        """Lấy danh sách cấp mới nhất. Cấp đang chọn không còn thì chọn cấp đầu tiên.

        Chỉ gọi ở màn hình bắt đầu: đang chơi hay vừa thua thì `selected_level` phải là cấp của lượt đó.
        """
        self.levels = self.stats.levels
        if self.levels and self.selected_level not in self.levels:
            self.selected_level = self.levels[0]

    def _can_play_again(self) -> bool:
        """Màn hình thua phải hiện một chút đã, để cú bấm nhảy hơi trễ không bị tính là chơi lại."""
        return self.game_over_time >= settings.GAME_OVER_INPUT_DELAY

    def _choose_answer(self, choice_index: int | None) -> None:
        """Chọn ô đáp án `choice_index` (đếm từ 0); None thì bỏ qua."""
        if choice_index is not None:
            self.quiz_round.choose(choice_index)

    def _play_answer_sound(self, is_correct: bool) -> None:
        """QuizRound gọi ngay lúc chọn đáp án hoặc hết giờ."""
        self.sounds.play(Sound.RIGHT if is_correct else Sound.WRONG)

    def reset_scene(self) -> None:
        """Dọn chướng ngại vật, đặt lại nhân vật và spawner.

        Không tạo object mới, vì spawner đã đăng ký handler trên bus.
        """
        self._clear_obstacles()
        self.player.reset()
        self.spawner.reset()

    def start_run(self) -> None:
        """Bắt đầu lượt mới: dọn cảnh, báo Game Manager rồi chạy."""
        self.reset_scene()
        self.score.reset()
        self.stats.start_run()
        self.bus.send(Channel.CORE, RunStarted(self.selected_level))
        self.state = GameState.RUNNING

    def go_to_start(self) -> None:
        """Về màn hình bắt đầu. Không cần báo Game Manager: lượt sau có RunStarted thì Manager đặt lại số."""
        self.reset_scene()
        self.state = GameState.START

    def _clear_obstacles(self) -> None:
        """Dọn mọi chướng ngại vật trên màn hình."""
        # Không dùng Group.empty(): chỉ kill() mới trả chướng ngại vật về pool
        for obstacle in self.obstacles.sprites():
            obstacle.kill()

    def update(self, delta_time: float) -> None:
        """Cập nhật một khung theo trạng thái, `delta_time` tính bằng giây.

        Lệnh của Game Manager tới lúc không chờ (ví dụ vừa bấm Esc về START) thì bị bỏ.
        """
        if self.state is GameState.QUIZ:
            self._update_quiz(delta_time)
            return
        # Lấy ra trước khi kiểm tra va chạm, để không bỏ nhầm ShowQuiz của lần đụng ngay trong khung này
        result = self.stats.take_game_over()
        self.stats.take_show_quiz()
        self.stats.take_run_resumed()
        if self.state is GameState.START:
            self._update_levels()
        elif self.state is GameState.GAME_OVER:
            self.game_over_time += delta_time
        elif self.state is GameState.RUNNING:
            if result is not None:
                self._end_run(result)
            else:
                self._update_running(delta_time)

    def _update_running(self, delta_time: float) -> None:
        """Cập nhật cảnh chơi, cộng điểm, sinh chướng ngại vật rồi kiểm tra va chạm."""
        # Vài khung đầu chưa có SpeedChanged thì chạy ở tốc độ gốc.
        # Đọc một lần: luồng của bus có thể ghi số mới giữa chừng
        speed = self.stats.speed
        if speed is not None:
            self.player.speed = speed
        self.all_sprites.update(delta_time)
        self.score.add_distance(self.player.speed * delta_time)
        # Sinh sau khi cập nhật: chướng ngại vật mới đã được tính sẵn đoạn trôi trong khung này
        self.spawner.update(delta_time)
        # So theo pixel chứ không theo rect, nếu không thì cúi vẫn đụng chướng ngại vật bay ngang đầu
        hit_obstacle = pygame.sprite.spritecollideany(self.player, self.obstacles, pygame.sprite.collide_mask)
        if hit_obstacle is not None:
            self.sounds.play(Sound.HIT)
            self.quiz_round.start()
            self.state = GameState.QUIZ
            # Điểm đi trước PlayerHit: hết tim thì đây là điểm cuối của lượt
            self.score.report()
            self.bus.send(Channel.CORE, PlayerHit())

    def _update_quiz(self, delta_time: float) -> None:
        """Cho đồng hồ của câu hỏi chạy; đang chờ Game Manager thì làm theo lệnh vừa nhận.

        Đang hiện kết quả thì chưa lấy lệnh ra, để người chơi xem xong đáp án đúng.
        """
        if self.quiz_round.update(delta_time):
            self._resume_run()
        elif self.quiz_round.phase is QuizPhase.WAITING:
            result = self.stats.take_game_over()
            question = self.stats.take_show_quiz()
            if result is not None:
                self._end_run(result)
            elif question is not None:
                self.quiz_round.ask(question)
            elif self.stats.take_run_resumed():
                self._resume_run()  # trả lời sai nhưng còn tim
            elif self.stats.quiz_error:
                self.go_to_start()  # không có câu hỏi nào: màn hình bắt đầu báo lỗi

    def _resume_run(self) -> None:
        """Trả lời xong: dọn chướng ngại vật, đặt nhân vật về mặt đất rồi chạy tiếp ngay."""
        self._clear_obstacles()
        self.spawner.drop_current_pattern()
        self.player.land()
        self.state = GameState.RUNNING

    def _end_run(self, result: GameOver) -> None:
        """Sang màn hình thua, hiện kết quả Game Manager gửi."""
        self.sounds.play(Sound.GAME_OVER)
        self.state = GameState.GAME_OVER
        self.game_over = result
        self.game_over_time = 0.0

    def draw(self) -> None:
        """Vẽ cảnh chơi, rồi HUD hoặc chữ của màn hình đang hiện."""
        self.screen.fill(settings.BACKGROUND)
        self.all_sprites.draw(self.screen)
        if self.state in (GameState.RUNNING, GameState.QUIZ):
            self.hud.draw(self.screen)
        if self.state is GameState.QUIZ:
            self.quiz_panel.draw(self.screen, self.quiz_round, pygame.mouse.get_pos())
        elif self.state is GameState.START:
            self.screens.draw_start(self.screen, self.levels, self.selected_level, self.stats.quiz_error)
        elif self.state is GameState.GAME_OVER:
            self.screens.draw_game_over(
                self.screen, self.game_over, self.selected_level, show_prompt=self._can_play_again()
            )
        pygame.display.flip()

    def run(self) -> None:
        """Chạy vòng lặp cho tới khi thoát rồi đóng pygame."""
        while self.running:
            delta_time = min(self.clock.tick(settings.FPS) / 1000, settings.MAX_DELTA_TIME)
            self.handle_events()
            self.update(delta_time)
            self.draw()
        pygame.quit()
