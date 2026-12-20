"""Các hằng số của Game Core: cửa sổ, lớp vẽ, mặt đất, nhân vật, chướng ngại vật và hình thay thế."""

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
SCROLL_SPEED = 360.0  # px/giây, tạm thời; Core 7 sẽ lấy tốc độ từ Game Manager

# dt lớn nhất cho một khung (giây), tránh nhảy cóc khi kéo cửa sổ hoặc máy khựng
MAX_DT = 0.05

# Nhân vật (px/giây và px/giây²)
PLAYER_X = 140  # toạ độ x của điểm giữa chân nhân vật
GRAVITY = 2600.0
JUMP_SPEED = 950.0  # vận tốc lúc bật nhảy
JUMP_CUT_SPEED = 550.0  # thả phím nhảy sớm thì vận tốc đi lên bị cắt còn mức này
FAST_FALL_SPEED = 1400.0  # bấm ↓ trên không thì rơi ít nhất với vận tốc này
ANIM_FRAME_MS = 100  # thời gian hiện mỗi khung hình động (ms)

# Chướng ngại vật
PATTERN_GAP = 420.0  # px ở tốc độ gốc, nghỉ từ chướng ngại vật cuối của pattern tới chướng ngại vật đầu của pattern sau
AIR_LOW_CLEARANCE = 16  # px từ mặt đất tới đáy chướng ngại vật bay "low"
OBSTACLE_ANIM_MS = 150  # thời gian hiện mỗi khung hình động của chướng ngại vật (ms)
OBSTACLE_PLACEHOLDER_SIZE = (40, 40)  # cỡ khối xám khi thiếu hình chướng ngại vật

# Khối xám vẽ thay khi thiếu hình
PLACEHOLDER_COLOR = (150, 150, 150)
PLACEHOLDER_DARK = (90, 90, 90)
