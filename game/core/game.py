"""Vòng lặp game: nhận phím, cập nhật và vẽ 60 khung mỗi giây; màn hình bắt đầu, lượt chơi, câu hỏi và màn hình thua."""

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
from game.events.definitions import LEVELS, GameOver, PlayerHit, RunStarted


class GameState(Enum):
    """Trạng thái của game.

    Chỉ ở RUNNING cảnh chơi mới chuyển động. Ở các trạng thái khác cảnh đứng yên: không cập nhật sprite
    và spawner nên spawner không xin pattern.
    """

    START = auto()  # màn hình bắt đầu, lúc mới mở game
    RUNNING = auto()  # đang chơi
    QUIZ = auto()  # vừa đụng chướng ngại vật, bảng câu hỏi hiện đè lên cảnh chơi
    GAME_OVER = auto()  # màn hình thua, cảnh lúc thua đứng yên phía sau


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


class Game:
    """Cửa sổ game và vòng lặp chính."""

    def __init__(self, bus: EventBus) -> None:
        # Bus chung của cả game. Spawner dùng bus để xin và nhận pattern, Game gửi PlayerHit, RunScore báo điểm,
        # ManagerStats nhận số của Game Manager; các issue sau dùng thêm.
        # Handler chạy trên luồng của channel chứ không phải vòng lặp game,
        # nên chỉ ghi lại giá trị, không gọi pygame.
        self.bus = bus

        pygame.init()
        self.screen = pygame.display.set_mode((settings.WIDTH, settings.HEIGHT))
        pygame.display.set_caption(settings.TITLE)
        self.clock = pygame.time.Clock()
        self.sounds = SoundPlayer()

        # Thứ mới nhất Game Manager gửi về (tim, cấp độ, tốc độ, điểm cao, câu hỏi, kết quả thua...)
        self.stats = ManagerStats(bus)
        self.score = RunScore(bus, self.stats)  # điểm của lượt, Core tự đếm
        # HUD, các màn hình và bảng câu hỏi tạo sau set_mode vì có nạp hình và font
        self.hud = Hud(self.stats, self.score)
        self.screens = Screens(self.stats)

        # Câu hỏi do Game Manager gửi, Core không biết tới Quiz
        self.quiz_round = QuizRound(bus, self._play_answer_sound)
        self.quiz_panel = QuizPanel(self.stats)

        # Tạo nhân vật trước vì mặt đất trôi theo tốc độ của nhân vật;
        # thứ tự vẽ vẫn do lớp (layer) quyết định
        self.player = Player(settings.GROUND_Y)
        self.ground = Ground(settings.GROUND_Y, self.player)
        self.all_sprites = pygame.sprite.LayeredUpdates()
        self.all_sprites.add(self.ground, layer=settings.LAYER_GROUND)
        self.all_sprites.add(self.player, layer=settings.LAYER_PLAYER)

        # Chướng ngại vật nằm trong cả all_sprites (để cập nhật và vẽ) lẫn obstacles (để update() tính
        # va chạm theo pixel bằng collide_mask).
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
        self.game_over: GameOver | None = None  # kết quả đang hiện ở màn hình thua
        self.game_over_time = 0.0  # số giây từ lúc vào GAME_OVER, để chờ GAME_OVER_INPUT_DELAY
        self._last_level: str | None = None  # cấp độ ở khung trước, để biết lúc nào vừa lên cấp
        self.running = True

    def handle_events(self) -> None:
        """Xử lý sự kiện trong hàng đợi của pygame, theo trạng thái (spec mục 3).

        | | Space | ↑ | Esc |
        |---|---|---|---|
        | START | bắt đầu lượt (Quiz không có câu hỏi thì không) | không làm gì | thoát game |
        | RUNNING | nhảy | nhảy | về START |
        | QUIZ | không làm gì | không làm gì | về START |
        | GAME_OVER | bắt đầu lượt, sau GAME_OVER_INPUT_DELAY giây | không làm gì | về START |

        Ở QUIZ: phím 1-4 (hàng số hoặc bàn phím số) hoặc click trái vào ô để chọn đáp án.
        Nút đóng cửa sổ thoát game ở mọi trạng thái.
        """
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if self.state is GameState.QUIZ and event.button == 1:
                    self._choose(self.quiz_panel.choice_at(event.pos))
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
                if self.player.jump():
                    self.sounds.play(Sound.JUMP)
            elif self.state is GameState.QUIZ:
                self._choose(_CHOICE_KEYS.get(event.key))
            elif event.key == pygame.K_SPACE:
                # Ở màn hình thua phải chờ một chút, để một cú bấm hơi trễ không bị tính là chơi lại
                # khi người chơi chưa kịp xem kết quả.
                #
                # Hỏi rõ GAME_OVER: game_over_time còn giữ số của lần thua trước
                waited = self.game_over_time >= settings.GAME_OVER_INPUT_DELAY
                if self.state is GameState.START and not self.stats.quiz_error:
                    self.start_run()
                elif self.state is GameState.GAME_OVER and waited:
                    self.start_run()

    def _choose(self, index: int | None) -> None:
        """Chọn ô đáp án `index` (đếm từ 0); None là phím hoặc chỗ click không ứng với ô nào."""
        if index is not None:
            self.quiz_round.choose(index)

    def _play_answer_sound(self, right: bool) -> None:
        """Phát tiếng ngay lúc chọn đáp án hoặc hết giờ (QuizRound gọi)."""
        self.sounds.play(Sound.RIGHT if right else Sound.WRONG)

    def _play_level_up_sound(self) -> None:
        """Phát tiếng khi cấp độ Game Manager gửi cao hơn cấp ở khung trước. Cấp đầu tiên của lượt thì không phát."""
        level = self.stats.level  # đọc một lần: luồng của bus có thể ghi cấp mới giữa chừng
        if level is None:
            return
        if self._last_level is not None and LEVELS.index(level) > LEVELS.index(self._last_level):
            self.sounds.play(Sound.LEVEL_UP)
        self._last_level = level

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

        Manager nhận RunStarted thì đặt lại số của lượt mới và gửi về (tim, cấp độ, tốc độ, điểm cao).
        """
        self.reset_scene()
        self.score.reset()
        # Quên số và kết quả thua của lượt trước, để lượt mới không hiện số cũ hay bị kết thúc nhầm
        self.stats.start_run()
        self._last_level = None
        self.bus.send(Channel.CORE, RunStarted())
        self.state = GameState.RUNNING

    def go_to_start(self) -> None:
        """Về màn hình bắt đầu (Esc ở mọi trạng thái khác START). Không gửi event nào cho Game Manager.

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
        """Cập nhật một khung theo trạng thái, `dt` tính bằng giây.

        Core không tự trừ tim và không tự quyết định hỏi, chạy tiếp hay thua: Game Manager gửi ShowQuiz,
        RunResumed hoặc GameOver, handler chỉ ghi lại, ở đây mới làm theo. Các lệnh này tới lúc không chờ (ví dụ vừa bấm Esc
        về START) thì bị bỏ.
        """
        # Cả ở QUIZ: đụng ngay lúc qua mốc lên cấp thì cấp mới tới khi bảng câu hỏi đã hiện
        if self.state in (GameState.RUNNING, GameState.QUIZ):
            self._play_level_up_sound()
        if self.state is GameState.QUIZ:
            self._update_quiz(dt)
            return
        # Lấy ra trước khi kiểm tra va chạm, để không bỏ nhầm ShowQuiz của lần đụng ngay trong khung này
        result = self.stats.take_game_over()
        self.stats.take_show_quiz()
        self.stats.take_run_resumed()
        if self.state is GameState.GAME_OVER:
            self.game_over_time += dt
        elif self.state is GameState.RUNNING:
            if result is not None:
                self._end_run(result)
            else:
                self._update_running(dt)

    def _update_running(self, dt: float) -> None:
        """Cập nhật mọi sprite, cộng điểm, sinh chướng ngại vật mới rồi kiểm tra va chạm.

        Đụng thì cảnh đứng yên (chướng ngại vật vừa đụng vẫn còn đó), báo điểm, gửi PlayerHit và chờ Game Manager.
        Sang QUIZ rồi nên không kiểm tra va chạm nữa: mỗi lần đụng gửi đúng một PlayerHit.
        Chỉ hàm này cộng điểm, nên điểm đứng yên lúc trả lời câu hỏi.
        """
        # Chưa nhận SpeedChanged của lượt này (vài khung đầu) thì nhân vật chạy ở tốc độ gốc.
        # Đọc một lần: luồng của bus có thể ghi số mới giữa chừng
        speed = self.stats.speed
        if speed is not None:
            self.player.speed = speed
        self.all_sprites.update(dt)
        self.score.add_distance(self.player.speed * dt)  # đúng đoạn cảnh vừa trôi trong khung này
        # Sinh sau khi cập nhật: chướng ngại vật mới đã được tính sẵn đoạn trôi trong khung này
        self.spawner.update(dt)
        # Kiểm tra sau cùng, theo vị trí đã cập nhật của khung này. So theo pixel (mask)
        # chứ không theo rect, nếu không thì cúi vẫn bị tính là đụng chướng ngại vật bay ngang đầu
        if pygame.sprite.spritecollideany(self.player, self.obstacles, pygame.sprite.collide_mask):
            self.sounds.play(Sound.HIT)
            self.quiz_round.start()
            self.state = GameState.QUIZ
            # Điểm đi trước PlayerHit: Manager cần đúng điểm lúc đụng để chọn cấp câu hỏi,
            # và đó cũng là điểm cuối nếu người chơi thua
            self.score.report()
            self.bus.send(Channel.CORE, PlayerHit())

    def _update_quiz(self, dt: float) -> None:
        """Cho đồng hồ của câu hỏi chạy; đang chờ Game Manager thì xem đã có câu hỏi, lệnh chạy tiếp hay kết quả thua chưa.

        Đang hiện kết quả thì chưa lấy lệnh ra, để người chơi xem xong đáp án đúng rồi mới chạy tiếp
        hoặc sang màn hình thua.
        """
        if self.quiz_round.update(dt):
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
        """Trả lời xong (đúng, hoặc sai mà còn tim): dọn chướng ngại vật, đặt nhân vật về mặt đất rồi chạy tiếp ngay.

        Không đếm ngược: spawner nghỉ PATTERN_GAP rồi mới sinh pattern mới, nên người chơi vẫn kịp chuẩn bị.
        """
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
        """Vẽ nền, mọi sprite theo thứ tự lớp, rồi HUD hoặc chữ của màn hình đang hiện, rồi đưa lên màn hình."""
        self.screen.fill(settings.BACKGROUND)
        self.all_sprites.draw(self.screen)
        if self.state in (GameState.RUNNING, GameState.QUIZ):
            self.hud.draw(self.screen)
        if self.state is GameState.QUIZ:
            self.quiz_panel.draw(self.screen, self.quiz_round, pygame.mouse.get_pos())
        elif self.state is GameState.START:
            self.screens.draw_start(self.screen, self.stats.quiz_error)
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
