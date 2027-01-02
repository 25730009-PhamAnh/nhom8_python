"""Đọc pattern từ game/data/obstacles/patterns.json và bốc ngẫu nhiên."""

import json
import random
import sys
from pathlib import Path

from game.events.definitions import Pattern, PatternItem

PATTERNS_FILE = Path(__file__).resolve().parents[1] / "data" / "obstacles" / "patterns.json"

# Dùng khi file lỗi hoặc không còn pattern hợp lệ
DEFAULT_PATTERNS = (
    Pattern("mot cuc da", (PatternItem("rock", 0),)),
    Pattern("ong ngang dau", (PatternItem("bee", 0, "head"),)),
    Pattern("ong thap", (PatternItem("bee", 0, "low"),)),
)


def _warn(message: str) -> None:
    print(f"Warning: {message}", file=sys.stderr)


def _read_list(path: Path) -> list | None:
    """Đọc một file JSON có gốc là list; không đọc được thì in cảnh báo rồi trả None."""
    try:
        # utf-8-sig đọc được cả file có BOM (hay gặp trên Windows)
        with open(path, encoding="utf-8-sig") as file:
            data = json.load(file)
    except (OSError, ValueError) as error:  # ValueError gồm cả JSONDecodeError, UnicodeDecodeError
        _warn(f"{path.name}: cannot read ({error}), using built-in data")
        return None
    if not isinstance(data, list):
        _warn(f"{path.name}: must be a JSON list [...], using built-in data")
        return None
    return data


def _parse_item(entry: object) -> PatternItem:
    """Đổi `[id, x]` hoặc `[id, x, độ cao]` thành PatternItem; sai thì ném ValueError."""
    if not isinstance(entry, list) or len(entry) not in (2, 3):
        raise ValueError(f"{entry!r} is not [id, x] or [id, x, height]")
    return PatternItem(*entry)


def _parse_pattern(row: object) -> Pattern:
    """Đổi một dòng JSON thành Pattern; sai thì ném ValueError."""
    if not isinstance(row, dict):
        raise ValueError("not an object {...}")
    obstacles = row.get("obstacles")
    if not isinstance(obstacles, list) or not obstacles:
        raise ValueError("obstacles must be a non-empty list")
    name = row.get("name")
    items = tuple(_parse_item(entry) for entry in obstacles)
    return Pattern(name if isinstance(name, str) else "", items)


def load_patterns(path: Path = PATTERNS_FILE) -> list[Pattern] | None:
    """Đọc các pattern, bỏ pattern sai. Cả file không dùng được thì trả None."""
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
        except ValueError as error:
            _warn(f"{path.name}: pattern '{name}' skipped: {error}")
    return patterns


class PatternBank:
    """Giữ các pattern. Đọc file một lần lúc tạo, nên lúc chơi không phải đọc file."""

    def __init__(self, path: Path = PATTERNS_FILE) -> None:
        patterns = load_patterns(path)
        if patterns == []:  # file đọc được nhưng không có pattern nào hợp lệ
            _warn(f"{path.name}: no valid pattern, using built-in data")
        self._patterns = patterns or list(DEFAULT_PATTERNS)
        self._last_pattern: Pattern | None = None  # để lần sau không bốc lại đúng nó

    def pick(self) -> Pattern:
        """Bốc ngẫu nhiên một pattern, khác pattern vừa bốc nếu còn cái khác."""
        other_patterns = [pattern for pattern in self._patterns if pattern != self._last_pattern]
        self._last_pattern = random.choice(other_patterns or self._patterns)
        return self._last_pattern
