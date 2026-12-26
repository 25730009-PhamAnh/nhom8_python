"""Đọc các pattern trong data/obstacles/patterns.json và bốc pattern hợp với cấp độ để gửi cho Core, lỗi thì dùng dữ liệu viết sẵn.

File này là Python thuần, không dùng pygame và không import Core (quy tắc ở game/events/definitions.py).
"""

import json
import random
import sys
from dataclasses import dataclass
from pathlib import Path

from game.events.definitions import LEVELS, Pattern, PatternItem

# Tính từ vị trí file này nên chạy game từ thư mục nào cũng tìm được dữ liệu
PATTERNS_FILE = Path(__file__).resolve().parents[2] / "data" / "obstacles" / "patterns.json"


@dataclass(frozen=True)
class LeveledPattern:
    """Một pattern kèm cấp thấp nhất được dùng. Cấp chỉ Manager dùng để chọn, không gửi cho Core."""

    min_level: str
    pattern: Pattern


# Dữ liệu dự phòng khi file thiếu, hỏng hoặc không còn pattern hợp lệ: game vẫn chơi được.
# Phải có ít nhất một pattern dùng được từ A1, để cấp nào cũng bốc được
DEFAULT_PATTERNS = (
    LeveledPattern("A1", Pattern("mot cuc da", (PatternItem("rock", 0),))),
    LeveledPattern("A2", Pattern("ong ngang dau", (PatternItem("bee", 0, "head"),))),
    LeveledPattern("A2", Pattern("ong thap", (PatternItem("bee", 0, "low"),))),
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


def _parse_item(entry: object) -> PatternItem:
    """Đổi một phần tử `[id, x]` hoặc `[id, x, độ cao]` thành PatternItem; sai thì ném ValueError.

    PatternItem tự kiểm tra dữ liệu. Id có trong obstacles.json hay không là việc của Core khi nhận pattern
    (Core in cảnh báo kèm tên pattern rồi bỏ pattern sai).
    """
    if not isinstance(entry, list) or len(entry) not in (2, 3):
        raise ValueError(f"{entry!r} is not [id, x] or [id, x, height]")
    return PatternItem(*entry)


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
    items = tuple(_parse_item(entry) for entry in obstacles)
    return LeveledPattern(min_level, Pattern(name if isinstance(name, str) else "", items))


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
            usable = tuple(leveled.pattern for leveled in patterns if leveled.min_level in allowed)
            if not usable:
                _warn(f"{path.name}: no pattern for level {level}, using built-in data")
                usable = tuple(leveled.pattern for leveled in DEFAULT_PATTERNS if leveled.min_level in allowed)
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
