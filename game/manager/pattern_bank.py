"""Đọc pattern từ game/data/obstacles/patterns.json và bốc pattern hợp với cấp độ."""

import json
import random
import sys
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

from game.events.definitions import LEVELS, Pattern, PatternItem

PATTERNS_FILE = Path(__file__).resolve().parents[1] / "data" / "obstacles" / "patterns.json"


@dataclass(frozen=True)
class LeveledPattern:
    """Một pattern kèm cấp thấp nhất được dùng."""

    min_level: str
    pattern: Pattern


# Dùng khi file lỗi hoặc không còn pattern hợp lệ. Phải có ít nhất một pattern cho A1, để cấp nào cũng bốc được
DEFAULT_PATTERNS = (
    LeveledPattern("A1", Pattern("mot cuc da", (PatternItem("rock", 0),))),
    LeveledPattern("A2", Pattern("ong ngang dau", (PatternItem("bee", 0, "head"),))),
    LeveledPattern("A2", Pattern("ong thap", (PatternItem("bee", 0, "low"),))),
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


def _parse_pattern(row: object) -> LeveledPattern:
    """Đổi một dòng JSON thành LeveledPattern; sai thì ném ValueError. Không ghi `min_level` là dùng được từ A1."""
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
    """Đọc các pattern, bỏ pattern sai. Cả file không dùng được thì trả None."""
    rows = _read_list(path)
    if rows is None:
        return None
    leveled_patterns = []
    for number, row in enumerate(rows, start=1):
        name = row.get("name") if isinstance(row, dict) else None
        if not isinstance(name, str) or not name:
            name = f"#{number}"
        try:
            leveled_patterns.append(_parse_pattern(row))
        except ValueError as error:
            _warn(f"{path.name}: pattern '{name}' skipped: {error}")
    return leveled_patterns


def _usable_patterns(leveled_patterns: Iterable[LeveledPattern], level: str) -> tuple[Pattern, ...]:
    """Các pattern dùng được ở `level`, tức là có `min_level` không cao hơn `level`."""
    allowed_levels = LEVELS[: LEVELS.index(level) + 1]
    return tuple(leveled.pattern for leveled in leveled_patterns if leveled.min_level in allowed_levels)


class PatternBank:
    """Giữ các pattern theo cấp độ. Đọc file một lần lúc tạo, nên lúc chơi không phải đọc file."""

    def __init__(self, path: Path = PATTERNS_FILE) -> None:
        leveled_patterns = load_patterns(path)
        if leveled_patterns == []:  # file đọc được nhưng không có pattern nào hợp lệ
            _warn(f"{path.name}: no valid pattern, using built-in data")
        if not leveled_patterns:
            leveled_patterns = list(DEFAULT_PATTERNS)
        # Cấp nào cũng có ít nhất một pattern
        self._patterns_by_level: dict[str, tuple[Pattern, ...]] = {}
        for level in LEVELS:
            usable_patterns = _usable_patterns(leveled_patterns, level)
            if not usable_patterns:
                _warn(f"{path.name}: no pattern for level {level}, using built-in data")
                usable_patterns = _usable_patterns(DEFAULT_PATTERNS, level)
            self._patterns_by_level[level] = usable_patterns
        self._last_pattern: Pattern | None = None  # để lần sau không bốc lại đúng nó

    def pick(self, level: str) -> Pattern:
        """Bốc ngẫu nhiên một pattern dùng được ở `level`, khác pattern vừa bốc nếu còn cái khác."""
        usable_patterns = self._patterns_by_level[level]
        other_patterns = [pattern for pattern in usable_patterns if pattern != self._last_pattern]
        self._last_pattern = random.choice(other_patterns or usable_patterns)
        return self._last_pattern
