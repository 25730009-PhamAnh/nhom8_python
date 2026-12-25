"""Đọc các pattern trong data/obstacles/patterns.json và bốc pattern hợp với cấp độ để gửi cho Core, lỗi thì dùng dữ liệu viết sẵn.

File này là Python thuần, không dùng pygame và không import Core (quy tắc ở game/events/definitions.py).
"""

import json
import math
import random
import sys
from pathlib import Path

from game.events.definitions import LEVELS

# Tính từ vị trí file này nên chạy game từ thư mục nào cũng tìm được dữ liệu
PATTERNS_FILE = Path(__file__).resolve().parents[2] / "data" / "obstacles" / "patterns.json"

# Một pattern đúng dạng của PatternsAdded: (name, obstacles).
# Mỗi chướng ngại vật là (id, x) với vật dưới đất, hoặc (id, x, height) với vật bay.
Pattern = tuple[str, tuple[tuple, ...]]

# (cấp thấp nhất được dùng, pattern). Cấp chỉ Manager dùng để chọn, không gửi cho Core
LeveledPattern = tuple[str, Pattern]

# Dữ liệu dự phòng khi file thiếu, hỏng hoặc không còn pattern hợp lệ: game vẫn chơi được.
# Phải có ít nhất một pattern dùng được từ A1, để cấp nào cũng bốc được
DEFAULT_PATTERNS: tuple[LeveledPattern, ...] = (
    ("A1", ("mot cuc da", (("rock", 0),))),
    ("A2", ("ong ngang dau", (("bee", 0, "head"),))),
    ("A2", ("ong thap", (("bee", 0, "low"),))),
)


def _warn(message: str) -> None:
    """In một dòng cảnh báo ra stderr (giống assets.py và obstacle_data.py)."""
    print(f"Warning: {message}", file=sys.stderr)


def _read_list(path: Path) -> list | None:
    """Đọc một file JSON có gốc là list; không đọc được thì in cảnh báo rồi trả None."""
    try:
        # utf-8-sig đọc được cả file có BOM (một số trình soạn thảo trên Windows lưu kèm BOM)
        with open(path, encoding="utf-8-sig") as file:
            data = json.load(file)
    except (OSError, ValueError) as err:  # ValueError gồm cả JSONDecodeError, UnicodeDecodeError
        _warn(f"{path.name}: cannot read ({err}), using built-in data")
        return None
    if not isinstance(data, list):
        _warn(f"{path.name}: must be a JSON list [...], using built-in data")
        return None
    return data


def _parse_obstacle(entry: object) -> tuple:
    """Đổi một phần tử `[id, x]` hoặc `[id, x, độ cao]` thành tuple; sai dạng thì ném ValueError.

    Chỉ kiểm tra dạng dữ liệu. Id có trong obstacles.json hay không, độ cao có đúng không
    là việc của Core khi nhận pattern (Core in cảnh báo kèm tên pattern rồi bỏ pattern sai).
    """
    if not isinstance(entry, list) or len(entry) not in (2, 3):
        raise ValueError(f"{entry!r} is not [id, x] or [id, x, height]")
    obstacle_id, x = entry[0], entry[1]
    if not isinstance(obstacle_id, str) or not obstacle_id:
        raise ValueError(f"bad obstacle id {obstacle_id!r}")
    # bool là lớp con của int trong Python nên phải loại riêng true/false.
    # NaN và Infinity (json của Python đọc được) làm pattern kẹt mãi nên cũng loại
    if (
        not isinstance(x, (int, float))
        or isinstance(x, bool)
        or (isinstance(x, float) and not math.isfinite(x))
        or x < 0
    ):
        raise ValueError(f"x of '{obstacle_id}' must be a number >= 0, got {x!r}")
    if len(entry) == 3 and not isinstance(entry[2], str):
        raise ValueError(f"height of '{obstacle_id}' must be a string, got {entry[2]!r}")
    return tuple(entry)


def _parse_pattern(row: object) -> LeveledPattern:
    """Đổi một dòng `{"name": ..., "min_level": ..., "obstacles": [...]}` thành LeveledPattern.

    Không ghi `min_level` thì dùng được từ cấp đầu tiên. Sai dạng thì ném ValueError.
    """
    if not isinstance(row, dict):
        raise ValueError("not an object {...}")
    obstacles = row.get("obstacles")
    if not isinstance(obstacles, list) or not obstacles:
        raise ValueError("obstacles must be a non-empty list")
    min_level = row.get("min_level", LEVELS[0])
    if min_level not in LEVELS:
        raise ValueError(f"min_level must be one of {', '.join(LEVELS)}, got {min_level!r}")
    name = row.get("name")
    return min_level, (name if isinstance(name, str) else "", tuple(_parse_obstacle(entry) for entry in obstacles))


def load_patterns(path: Path = PATTERNS_FILE) -> list[LeveledPattern] | None:
    """Đọc các pattern, bỏ qua cả pattern nếu có một chỗ sai dạng.

    Trả None nếu cả file không dùng được (thiếu, hỏng, gốc không phải list).
    Khoá lạ trong một dòng được bỏ qua.
    """
    rows = _read_list(path)
    if rows is None:
        return None
    patterns = []
    for number, row in enumerate(rows, start=1):
        name = row.get("name") if isinstance(row, dict) else None
        if not isinstance(name, str) or not name:
            name = f"#{number}"
        try:
            patterns.append(_parse_pattern(row))
        except ValueError as err:
            _warn(f"{path.name}: pattern '{name}' skipped: {err}")
    return patterns


class PatternBank:
    """Giữ các pattern đã đọc và bốc ngẫu nhiên một pattern hợp với cấp độ mỗi lần Core xin.

    Đọc file một lần lúc tạo, nên bốc pattern lúc chơi không đọc file và trả lời Core ngay.
    """

    def __init__(self, path: Path = PATTERNS_FILE) -> None:
        patterns = load_patterns(path)
        if not patterns:
            if patterns is not None:  # file đọc được nhưng không có pattern nào hợp lệ
                _warn(f"{path.name}: no valid pattern, using built-in data")
            patterns = list(DEFAULT_PATTERNS)
        # Chia sẵn theo cấp: cấp nào cũng có ít nhất một pattern
        self._by_level: dict[str, tuple[Pattern, ...]] = {}
        for index, level in enumerate(LEVELS):
            allowed = LEVELS[: index + 1]
            usable = tuple(pattern for min_level, pattern in patterns if min_level in allowed)
            if not usable:
                _warn(f"{path.name}: no pattern for level {level}, using built-in data")
                usable = tuple(pattern for min_level, pattern in DEFAULT_PATTERNS if min_level in allowed)
            self._by_level[level] = usable
        self._last: Pattern | None = None  # pattern vừa bốc, để lần sau không bốc lại đúng nó

    def pick(self, level: str) -> Pattern:
        """Bốc ngẫu nhiên một pattern dùng được ở `level` (một trong LEVELS).

        Không giống pattern vừa bốc, trừ khi cấp đó chỉ có một pattern.
        """
        usable = self._by_level[level]
        choices = [pattern for pattern in usable if pattern != self._last] or usable
        self._last = random.choice(choices)
        return self._last
