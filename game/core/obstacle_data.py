"""Đọc danh mục chướng ngại vật và kiểm tra pattern Game Manager gửi."""

import json
import sys
from dataclasses import dataclass, replace
from pathlib import Path

from game.events.definitions import Pattern

OBSTACLES_DIR = Path(__file__).resolve().parents[2] / "data" / "obstacles"
CATALOG_FILE = "obstacles.json"

TYPES = ("ground", "air")  # đặt trên mặt đất hay trên trời


@dataclass(frozen=True)
class ObstacleDef:
    """Một dòng trong danh mục. `frames` là tên các file hình, nhiều file là hình động."""

    id: str
    type: str
    frames: tuple[str, ...]


# Luôn dùng được kể cả khi file lỗi, vì pattern dự phòng của Manager cần chúng
DEFAULT_CATALOG = {
    obstacle.id: obstacle
    for obstacle in (
        ObstacleDef("spikes", "ground", ("obstacle_spikes.png",)),
        ObstacleDef("rock", "ground", ("obstacle_rock.png",)),
        ObstacleDef("bush", "ground", ("obstacle_bush.png",)),
        ObstacleDef("cactus", "ground", ("obstacle_cactus.png",)),
        ObstacleDef("bee", "air", ("obstacle_bee_1.png", "obstacle_bee_2.png")),
    )
}


def _warn(message: str) -> None:
    print(f"Warning: {message}", file=sys.stderr)


def _read_list(path: Path) -> list | None:
    """Đọc một file JSON có gốc là list; không đọc được thì in cảnh báo rồi trả None."""
    try:
        # utf-8-sig đọc được cả file có BOM (hay gặp trên Windows)
        with open(path, encoding="utf-8-sig") as file:
            data = json.load(file)
    except (OSError, ValueError) as err:  # ValueError gồm cả JSONDecodeError, UnicodeDecodeError
        _warn(f"{path.name}: cannot read ({err}), using built-in data")
        return None
    if not isinstance(data, list):
        _warn(f"{path.name}: must be a JSON list [...], using built-in data")
        return None
    return data


def _catalog_problem(row: object, catalog: dict[str, ObstacleDef]) -> str | None:
    """Lý do dòng danh mục bị sai, hoặc None nếu dùng được."""
    if not isinstance(row, dict):
        return "not an object {...}"
    obstacle_id = row.get("id")
    if not isinstance(obstacle_id, str) or not obstacle_id:
        return "missing id"
    if obstacle_id in catalog:
        return f"duplicate id '{obstacle_id}'"
    if row.get("type") not in TYPES:
        return f"unknown type {row.get('type')!r} (use \"ground\" or \"air\")"
    frames = row.get("frames")
    if not isinstance(frames, list) or not frames or not all(isinstance(f, str) and f for f in frames):
        return "frames must be a non-empty list of file names"
    return None


def load_catalog(path: Path) -> dict[str, ObstacleDef] | None:
    """Đọc danh mục, bỏ dòng sai. Cả file không dùng được thì trả None."""
    rows = _read_list(path)
    if rows is None:
        return None
    catalog: dict[str, ObstacleDef] = {}
    for number, row in enumerate(rows, start=1):
        problem = _catalog_problem(row, catalog)
        if problem is not None:
            _warn(f"{path.name}: row {number} skipped: {problem}")
            continue
        catalog[row["id"]] = ObstacleDef(row["id"], row["type"], tuple(row["frames"]))
    return catalog


def check_pattern(pattern: Pattern, catalog: dict[str, ObstacleDef]) -> Pattern:
    """Kiểm tra id có thật và chỉ chướng ngại vật bay mới có độ cao; sai thì ném ValueError.

    Trả lại pattern với các chướng ngại vật sắp theo `x` tăng dần.
    """
    if not isinstance(pattern, Pattern):
        raise ValueError(f"{pattern!r} is not a Pattern")
    for item in pattern.items:
        if item.id not in catalog:
            raise ValueError(f"unknown obstacle id {item.id!r}")
        if catalog[item.id].type == "ground" and item.height is not None:
            raise ValueError(f"ground obstacle '{item.id}' takes no height")
        if catalog[item.id].type == "air" and item.height is None:
            raise ValueError(f"air obstacle '{item.id}' needs a height \"low\" or \"head\"")
    return replace(pattern, items=tuple(sorted(pattern.items, key=lambda item: item.x)))


def load_obstacle_data() -> dict[str, ObstacleDef]:
    """Các loại viết sẵn cộng với danh mục đọc từ file; trùng id thì dùng dòng trong file."""
    catalog = load_catalog(OBSTACLES_DIR / CATALOG_FILE)
    if catalog == {}:
        _warn(f"{CATALOG_FILE}: no valid obstacle, using built-in data")
    return {**DEFAULT_CATALOG, **(catalog or {})}
