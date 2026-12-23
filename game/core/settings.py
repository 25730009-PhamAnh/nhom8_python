"""Các hằng số của Game Core: cửa sổ, lớp vẽ, mặt đất, nhân vật, điểm, chướng ngại vật, hình thay thế, chữ, HUD, các màn hình và bảng câu hỏi."""

# Cửa sổ
WIDTH = 960
HEIGHT = 540
FPS = 60
TITLE = "English Dash"
BACKGROUND = (255, 255, 255)

# Thứ tự lớp vẽ: số lớn vẽ sau, nằm trên
LAYER_GROUND = 0
LAYER_OBSTACLES = 1
LAYER_PLAYER = 2

# Mặt đất
GROUND_Y = 430  # mép trên mặt đất, chân nhân vật đứng ở đây

# dt lớn nhất cho một khung (giây), tránh nhảy cóc khi kéo cửa sổ hoặc máy khựng
MAX_DT = 0.05

# Nhân vật (px/giây và px/giây²)
PLAYER_X = 140  # toạ độ x của điểm giữa chân nhân vật
# Tốc độ chạy của nhân vật. Nhân vật đứng yên, mặt đất và chướng ngại vật trôi sang trái
# với tốc độ này. Đây cũng là "tốc độ gốc" mà các pattern chướng ngại vật được thiết kế theo.
# Tạm thời là hằng số; Core 7 sẽ lấy tốc độ từ Game Manager.
PLAYER_SPEED = 360.0
GRAVITY = 2600.0
JUMP_SPEED = 950.0  # vận tốc lúc bật nhảy
JUMP_CUT_SPEED = 550.0  # thả phím nhảy sớm thì vận tốc đi lên bị cắt còn mức này
FAST_FALL_SPEED = 1400.0  # bấm ↓ trên không thì rơi ít nhất với vận tốc này
ANIM_FRAME_MS = 100  # thời gian hiện mỗi khung hình động (ms)

# Điểm
PIXELS_PER_POINT = 10  # chạy chừng này px thì được 1 điểm; bằng pixels_per_point trong data/config.json, đổi thì sửa cả hai
SCORE_REPORT_STEP = 100  # cứ qua chừng này điểm thì báo Game Manager một lần

# Chướng ngại vật
PATTERN_GAP = 420.0  # px ở tốc độ gốc (nên > 0), nghỉ từ chướng ngại vật cuối của pattern tới chướng ngại vật đầu của pattern sau
PATTERN_REQUEST_RETRY = 1.0  # giây; hàng đợi pattern vẫn trống thì sau chừng này giây xin Game Manager lại
AIR_LOW_CLEARANCE = 16  # px từ mặt đất tới đáy chướng ngại vật bay "low"
OBSTACLE_ANIM_MS = 150  # thời gian hiện mỗi khung hình động của chướng ngại vật (ms)
OBSTACLE_PLACEHOLDER_SIZE = (40, 40)  # cỡ khối xám khi thiếu hình chướng ngại vật

# Khối xám vẽ thay khi thiếu hình
PLACEHOLDER_COLOR = (150, 150, 150)
PLACEHOLDER_DARK = (90, 90, 90)

# Chữ và HUD
FONT_FILE = "pixel.ttf"  # Pixelify Sans, trong assets/fonts; không có file thì dùng font mặc định của pygame
TEXT_COLOR = (40, 40, 40)  # xám đậm, đơn sắc
# Pixelify Sans vẽ trên lưới ô vuông, mỗi ô cao khoảng 1/11 cỡ chữ. Cỡ chữ là bội của 11 thì mỗi ô
# vừa đúng một số nguyên điểm ảnh, nét chữ đều nhau. Đổi font thì chỉnh lại cả ba cỡ chữ.
HUD_FONT_SIZE = 22
HUD_MARGIN = 16  # px, lề từ mép màn hình tới tim và chữ của HUD
HEART_SIZE = (32, 32)  # hình tim phải đúng cỡ này, code không thu phóng
HEART_GAP = 6  # px giữa hai tim

# Màn hình bắt đầu và màn hình thua
TITLE_FONT_SIZE = 77  # chữ to: "English Dash", "GAME OVER"
SCREEN_FONT_SIZE = 33  # các dòng còn lại
OVERLAY_ALPHA = 180  # độ đục (0..255) của lớp trắng phủ lên cảnh chơi ở màn hình thua
GAME_OVER_INPUT_DELAY = 0.5  # giây; vào màn hình thua chừng này giây rồi Space mới chơi lại được

# Bảng câu hỏi (thời gian tính bằng giây)
ANSWER_TIME = 20.0  # thời gian trả lời một câu
TIMER_BLINK_FROM = 5.0  # còn chừng này giây thì thanh thời gian nhấp nháy
CORRECT_SHOW_TIME = 1.0  # hiện kết quả đúng
WRONG_SHOW_TIME = 1.5  # hiện kết quả sai
BLINK_PERIOD = 0.25  # nhấp nháy: chừng này giây thì đổi đậm nhạt một lần

QUIZ_RECT = (80, 56, 800, 468)  # x, y, rộng, cao của bảng; nằm dưới HUD để không che tim và điểm
QUIZ_OVERLAY = (90, 90, 90, 150)  # lớp xám mờ phủ lên cảnh chơi phía sau bảng, số cuối là độ đục (0..255)
QUIZ_TIMER_TRACK = (225, 225, 225)  # phần đã trôi qua của thanh thời gian
QUIZ_BIG_FONT_SIZE = 33  # tiêu đề, câu hỏi và đáp án ngắn
QUIZ_SMALL_FONT_SIZE = 22  # các dòng còn lại, và câu hỏi hay đáp án dài

# Đếm ngược 3-2-1 trước khi chạy tiếp
COUNTDOWN_FROM = 3
COUNTDOWN_STEP = 1.0  # giây cho mỗi số
COUNTDOWN_FONT_SIZE = 110
