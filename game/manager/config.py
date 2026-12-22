"""Game config: đọc các con số chỉnh được của game từ data/config.json, lỗi thì dùng giá trị mặc định.

File này là Python thuần, không dùng pygame và không import Core (quy tắc ở game/events/definitions.py).
"""

import json
import math
import sys
from dataclasses import dataclass, fields, replace
from pathlib import Path

# Tính từ vị trí file này nên chạy game từ thư mục nào cũng tìm được dữ liệu
ROOT_DIR = Path(__file__).resolve().parents[2]
CONFIG_FILE = ROOT_DIR / "data" / "config.json"


@dataclass(frozen=True)
class GameConfig:
    """Các con số chỉnh được của game; giá trị ghi ở đây là mặc định khi file thiếu, hỏng hoặc sai.

    Chỉnh độ khó bằng cách sửa data/config.json, không phải sửa code.
    """

    lives: int = 3  # số tim mỗi lượt
    initial_speed: float = 360.0  # tốc độ lúc bắt đầu lượt (px/giây), bằng PLAYER_SPEED trong game/core/settings.py
    max_speed: float = 720.0  # tốc độ tối đa (px/giây)
    speed_step_points: int = 100  # cứ chừng này điểm thì tăng tốc một nấc
    speed_step_increase: float = 18.0  # mỗi nấc tăng bao nhiêu px/giây
    pixels_per_point: float = 10.0  # chạy bao nhiêu pixel thì được 1 điểm
    points_per_level: int = 500  # cứ chừng này điểm thì lên một cấp (A1, A2, B1, B2, C1)
    answer_time: float = 20.0  # thời gian trả lời mỗi câu hỏi (giây)
    high_score_file: str = "data/highscore.json"  # đường dẫn tính từ thư mục gốc repo

    @property
    def high_score_path(self) -> Path:
        """Đường dẫn đầy đủ của file điểm cao (tính từ thư mục gốc repo)."""
        return ROOT_DIR / self.high_score_file


def _warn(message: str) -> None:
    """In một dòng cảnh báo ra stderr (giống assets.py và obstacle_data.py)."""
    print(f"Warning: {message}", file=sys.stderr)


def _read_object(path: Path) -> dict:
    """Đọc một file JSON có gốc là object {...}; không đọc được thì in cảnh báo rồi trả dict rỗng."""
    try:
        # utf-8-sig đọc được cả file có BOM (một số trình soạn thảo trên Windows lưu kèm BOM)
        with open(path, encoding="utf-8-sig") as file:
            data = json.load(file)
    except (OSError, ValueError) as err:  # ValueError gồm cả JSONDecodeError, UnicodeDecodeError
        _warn(f"{path.name}: cannot read ({err}), using default config")
        return {}
    if not isinstance(data, dict):
        _warn(f"{path.name}: must be a JSON object {{...}}, using default config")
        return {}
    return data


def _valid(value: object, default: object) -> object | None:
    """Trả về giá trị hợp lệ (cùng kiểu với `default`, số thì phải > 0), sai thì trả None."""
    if isinstance(value, bool):  # bool là lớp con của int trong Python nên phải loại riêng true/false
        return None
    if isinstance(default, str):
        return value if isinstance(value, str) and value.strip() else None
    if isinstance(default, int):
        return value if isinstance(value, int) and value > 0 else None
    if isinstance(default, float) and isinstance(value, (int, float)):
        try:
            number = float(value)
        except OverflowError:  # số nguyên quá lớn không đổi được sang float
            return None
        # NaN và Infinity (json của Python đọc được) làm game hỏng nên cũng loại
        return number if math.isfinite(number) and number > 0 else None
    return None


def load_config(path: Path = CONFIG_FILE) -> GameConfig:
    """Đọc config từ file JSON. Không bao giờ ném lỗi.

    File không dùng được (thiếu, hỏng, gốc không phải object) thì in cảnh báo rồi dùng mặc định.
    Khoá nào thiếu thì dùng mặc định của khoá đó; khoá sai kiểu hoặc sai giá trị thì in cảnh báo
    rồi cũng dùng mặc định. Khoá lạ được bỏ qua, để sau này thêm khoá không phải sửa code đọc file.
    """
    data = _read_object(path)
    defaults = GameConfig()
    values = {}
    for field in fields(GameConfig):
        if field.name not in data:
            continue
        default = getattr(defaults, field.name)
        value = _valid(data[field.name], default)
        if value is None:
            _warn(f"{path.name}: invalid '{field.name}' {data[field.name]!r}, using {default!r}")
        else:
            values[field.name] = value
    config = GameConfig(**values)
    if config.max_speed < config.initial_speed:
        _warn(f"{path.name}: max_speed is lower than initial_speed, using max_speed = initial_speed")
        config = replace(config, max_speed=config.initial_speed)
    return config
