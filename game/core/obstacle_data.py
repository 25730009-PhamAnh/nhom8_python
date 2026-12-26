"""Đọc danh mục chướng ngại vật trong data/obstacles (lỗi thì dùng dữ liệu viết sẵn) và kiểm tra pattern Manager gửi.

File này là Python thuần, không dùng pygame.
"""

import json
import sys
from dataclasses import dataclass, replace
from pathlib import Path

from game.events.definitions import Pattern

# Tính từ vị trí file này nên chạy game từ thư mục nào cũng tìm được dữ liệu
OBSTACLES_DIR = Path(__file__).resolve().parents[2] / "data" / "obstacles"
CATALOG_FILE = "obstacles.json"

TYPES = ("ground", "air")  # loại chỉ quyết định chỗ vẽ: trên mặt đất hay trên trời


@dataclass(frozen=True)
class ObstacleDef:
    """Một dòng trong danh mục: id, loại và tên các file hình (nhiều file là hình động)."""

    id: str
    type: str
    frames: tuple[str, ...]


# Các loại viết sẵn, luôn dùng được kể cả khi file thiếu, hỏng hoặc không ghi: pattern dự phòng của Manager cần chúng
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
    """In cảnh báo ra stderr (giống assets.py) để người thiết kế biết chỗ nào sai."""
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


def _catalog_problem(row: object, catalog: dict[str, ObstacleDef]) -> str | None:
    """Trả lý do một dòng danh mục bị sai, hoặc None nếu dòng đó dùng được."""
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
    """Đọc danh mục chướng ngại vật, bỏ qua dòng sai.

    Trả None nếu cả file không dùng được (thiếu, hỏng, gốc không phải list).
    Khoá lạ trong một dòng được bỏ qua, để sau này thêm trường không phải sửa code.
    """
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
    """Kiểm tra pattern Manager gửi theo danh mục rồi trả lại nó với các chướng ngại vật sắp theo `x` tăng dần.

    Pattern đã tự kiểm tra dữ liệu lúc tạo; ở đây chỉ kiểm tra phần cần danh mục: id có thật, và chỉ chướng ngại
    vật bay mới có độ cao. Sai thì ném ValueError.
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
    """Các loại viết sẵn cộng với danh mục đọc từ file; trùng id thì dùng dòng trong file.

    Luôn giữ các loại viết sẵn, để danh mục bị sửa sai cũng không làm Core bỏ hết pattern Manager gửi.
    """
    catalog = load_catalog(OBSTACLES_DIR / CATALOG_FILE)
    if catalog == {}:
        _warn(f"{CATALOG_FILE}: no valid obstacle, using built-in data")
    return {**DEFAULT_CATALOG, **(catalog or {})}
