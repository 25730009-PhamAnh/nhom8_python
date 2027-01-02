"""Đọc pattern từ game/data/obstacles/patterns.json và bốc ngẫu nhiên theo điểm của người chơi."""

import json
import random
import sys
from pathlib import Path

from game.events.definitions import DEFAULT_REST, Pattern, PatternItem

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


def _parse_pattern(row: object) -> tuple[int, Pattern]:
    """Đổi một dòng JSON thành (min_score, Pattern); sai thì ném ValueError."""
    if not isinstance(row, dict):
        raise ValueError("not an object {...}")
    obstacles = row.get("obstacles")
    if not isinstance(obstacles, list) or not obstacles:
        raise ValueError("obstacles must be a non-empty list")
    min_score = row.get("min_score", 0)
    if not isinstance(min_score, int) or isinstance(min_score, bool) or min_score < 0:
        raise ValueError(f"min_score must be an integer >= 0, got {min_score!r}")
    name = row.get("name")
    items = tuple(_parse_item(entry) for entry in obstacles)
    return min_score, Pattern(name if isinstance(name, str) else "", items, row.get("rest", DEFAULT_REST))


def load_patterns(path: Path = PATTERNS_FILE) -> dict[int, list[Pattern]] | None:
    """Đọc các pattern, gom theo `min_score`, bỏ pattern sai. Cả file không dùng được thì trả None."""
    rows = _read_list(path)
    if rows is None:
        return None
    patterns_by_score: dict[int, list[Pattern]] = {}
    for number, row in enumerate(rows, start=1):
        name = row.get("name") if isinstance(row, dict) else None
        if not isinstance(name, str) or not name:
            name = f"#{number}"
        try:
            min_score, pattern = _parse_pattern(row)
        except ValueError as error:
            _warn(f"{path.name}: pattern '{name}' skipped: {error}")
        else:
            patterns_by_score.setdefault(min_score, []).append(pattern)
    return patterns_by_score


class PatternBank:
    """Giữ các pattern theo mức điểm. Đọc file một lần lúc tạo, nên lúc chơi không phải đọc file."""

    def __init__(self, path: Path = PATTERNS_FILE) -> None:
        patterns_by_score = load_patterns(path)
        if patterns_by_score == {}:  # file đọc được nhưng không có pattern nào hợp lệ
            _warn(f"{path.name}: no valid pattern, using built-in data")
        self._patterns_by_score = patterns_by_score or {0: list(DEFAULT_PATTERNS)}
        self._last_pattern: Pattern | None = None  # để lần sau không bốc lại đúng nó

    def pick(self, score: int) -> Pattern:
        """Bốc ngẫu nhiên một pattern ở mức cao nhất mà `score` đã tới, khác pattern vừa bốc nếu còn cái khác."""
        # Chưa tới mức nào (file không có pattern từ 0 điểm) thì dùng mức thấp nhất
        lowest = min(self._patterns_by_score)
        reached = max((min_score for min_score in self._patterns_by_score if min_score <= score), default=lowest)
        patterns = self._patterns_by_score[reached]
        other_patterns = [pattern for pattern in patterns if pattern != self._last_pattern]
        self._last_pattern = random.choice(other_patterns or patterns)
        return self._last_pattern
