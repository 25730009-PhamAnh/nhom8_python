"""Game config: các con số chỉnh được của game, đọc từ game/data/config.json."""

import json
import math
import sys
from dataclasses import dataclass, fields, replace
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
CONFIG_FILE = ROOT_DIR / "game" / "data" / "config.json"


@dataclass(frozen=True)
class GameConfig:
    """Các con số chỉnh được của game; giá trị ở đây là mặc định khi file thiếu hoặc sai."""

    lives: int = 3  # số tim mỗi lượt
    initial_speed: float = 360.0  # tốc độ lúc bắt đầu lượt (px/giây)
    max_speed: float = 1080.0  # tốc độ tối đa (px/giây)
    speed_step_points: int = 100  # cứ chừng này điểm thì tăng tốc một nấc
    speed_step_increase: float = 12.0  # mỗi nấc tăng bao nhiêu px/giây
    pixels_per_point: float = 10.0  # chạy bao nhiêu pixel thì được 1 điểm
    points_per_level: int = 1000  # cứ chừng này điểm thì lên một cấp (A1, A2, B1, B2, C1)
    answer_time: float = 20.0  # thời gian trả lời mỗi câu hỏi (giây)
    quiz_server_url: str = "http://127.0.0.1:5001"  # địa chỉ của Quiz Manager, nơi game lấy câu hỏi
    high_score_file: str = "game/data/highscore.json"  # đường dẫn tính từ thư mục gốc repo

    @property
    def high_score_path(self) -> Path:
        """Đường dẫn đầy đủ của file điểm cao."""
        return ROOT_DIR / self.high_score_file


def _warn(message: str) -> None:
    print(f"Warning: {message}", file=sys.stderr)


def _read_object(path: Path) -> dict:
    """Đọc một file JSON có gốc là object; không đọc được thì in cảnh báo rồi trả dict rỗng."""
    try:
        # utf-8-sig đọc được cả file có BOM (hay gặp trên Windows)
        with open(path, encoding="utf-8-sig") as file:
            data = json.load(file)
    except (OSError, ValueError) as error:  # ValueError gồm cả JSONDecodeError, UnicodeDecodeError
        _warn(f"{path.name}: cannot read ({error}), using default config")
        return {}
    if not isinstance(data, dict):
        _warn(f"{path.name}: must be a JSON object {{...}}, using default config")
        return {}
    return data


def _valid_or_none(value: object, default_value: object) -> object | None:
    """`value` nếu hợp lệ (cùng kiểu với `default_value`, số thì phải > 0), không thì None."""
    if isinstance(value, bool):  # bool cũng là int nên phải loại riêng
        return None
    if isinstance(default_value, str):
        return value if isinstance(value, str) and value.strip() else None
    if isinstance(default_value, int):
        return value if isinstance(value, int) and value > 0 else None
    if isinstance(default_value, float) and isinstance(value, (int, float)):
        try:
            number = float(value)
        except OverflowError:  # số nguyên quá lớn không đổi được sang float
            return None
        # json của Python đọc được cả NaN và Infinity
        return number if math.isfinite(number) and number > 0 else None
    return None


def load_config(path: Path = CONFIG_FILE) -> GameConfig:
    """Đọc config từ file JSON. Không bao giờ ném lỗi: khoá thiếu hoặc sai thì dùng giá trị mặc định."""
    file_values = _read_object(path)
    defaults = GameConfig()
    valid_values = {}
    for field in fields(GameConfig):
        if field.name not in file_values:
            continue
        file_value = file_values[field.name]
        default_value = getattr(defaults, field.name)
        valid_value = _valid_or_none(file_value, default_value)
        if valid_value is None:
            _warn(f"{path.name}: invalid '{field.name}' {file_value!r}, using {default_value!r}")
        else:
            valid_values[field.name] = valid_value
    config = GameConfig(**valid_values)
    if config.max_speed < config.initial_speed:
        _warn(f"{path.name}: max_speed is lower than initial_speed, using max_speed = initial_speed")
        config = replace(config, max_speed=config.initial_speed)
    return config
