"""Đọc danh mục chướng ngại vật và các pattern trong data/obstacles, lỗi thì dùng dữ liệu viết sẵn.

File này là Python thuần, không dùng pygame.
"""

import json
import math
import sys
from dataclasses import dataclass
from pathlib import Path

# Tính từ vị trí file này nên chạy game từ thư mục nào cũng tìm được dữ liệu
OBSTACLES_DIR = Path(__file__).resolve().parents[2] / "data" / "obstacles"
CATALOG_FILE = "obstacles.json"
PATTERNS_FILE = "patterns.json"

TYPES = ("ground", "air")  # loại chỉ quyết định chỗ vẽ: trên mặt đất hay trên trời
HEIGHTS = ("low", "head")  # độ cao của chướng ngại vật bay: "low" phải nhảy, "head" phải cúi


@dataclass(frozen=True)
class ObstacleDef:
    """Một dòng trong danh mục: id, loại và tên các file hình (nhiều file là hình động)."""

    id: str
    type: str
    frames: tuple[str, ...]


@dataclass(frozen=True)
class PatternItem:
    """Một chướng ngại vật trong pattern.

    `x` tính bằng px ở tốc độ gốc, đo từ chướng ngại vật đầu tiên của pattern.
    `height` là "low" hoặc "head" với chướng ngại vật bay, `None` với chướng ngại vật dưới đất.
    """

    id: str
    x: float
    height: str | None


@dataclass(frozen=True)
class Pattern:
    """Một pattern: tên (chỉ để đọc cho dễ) và các chướng ngại vật đã sắp theo `x` tăng dần."""

    name: str
    items: tuple[PatternItem, ...]


# Dữ liệu dự phòng khi file thiếu, hỏng hoặc không còn pattern hợp lệ: game vẫn chơi được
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
DEFAULT_PATTERNS = [
    Pattern("mot cuc da", (PatternItem("rock", 0, None),)),
    Pattern("ong ngang dau", (PatternItem("bee", 0, "head"),)),
    Pattern("ong thap", (PatternItem("bee", 0, "low"),)),
]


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


def _parse_item(entry: object, catalog: dict[str, ObstacleDef]) -> PatternItem:
    """Đổi một phần tử `[id, x]` hoặc `[id, x, độ cao]` thành PatternItem; sai thì ném ValueError.

    Nhận cả list (đọc từ file JSON) lẫn tuple (nhận qua event).
    """
    if not isinstance(entry, (list, tuple)) or len(entry) < 2:
        raise ValueError(f"{entry!r} is not [id, x] or [id, x, height]")
    obstacle_id, x = entry[0], entry[1]
    if not isinstance(obstacle_id, str) or obstacle_id not in catalog:
        raise ValueError(f"unknown obstacle id {obstacle_id!r}")
    # bool là lớp con của int trong Python nên phải loại riêng true/false.
    # NaN và Infinity (json của Python đọc được) làm pattern kẹt mãi nên cũng loại; chỉ kiểm tra
    # với float, vì số nguyên rất dài thì math.isfinite() ném OverflowError
    if (
        not isinstance(x, (int, float))
        or isinstance(x, bool)
        or (isinstance(x, float) and not math.isfinite(x))
        or x < 0
    ):
        raise ValueError(f"x of '{obstacle_id}' must be a number >= 0, got {x!r}")
    if catalog[obstacle_id].type == "ground":
        if len(entry) != 2:
            raise ValueError(f"ground obstacle '{obstacle_id}' takes [id, x] only")
        return PatternItem(obstacle_id, x, None)
    if len(entry) != 3 or entry[2] not in HEIGHTS:
        raise ValueError(f"air obstacle '{obstacle_id}' needs a height \"low\" or \"head\"")
    return PatternItem(obstacle_id, x, entry[2])


def parse_pattern(name: str, entries: object, catalog: dict[str, ObstacleDef]) -> Pattern:
    """Kiểm tra một pattern rồi trả Pattern với các chướng ngại vật sắp theo `x` tăng dần.

    `entries` là danh sách `[id, x]` hoặc `[id, x, độ cao]`, viết bằng list (file JSON) hay tuple (event)
    đều được. Dùng chung cho lúc đọc patterns.json và lúc nhận pattern qua event. Sai thì ném ValueError.
    """
    if not isinstance(entries, (list, tuple)) or not entries:
        raise ValueError("obstacles must be a non-empty list or tuple")
    items = sorted((_parse_item(entry, catalog) for entry in entries), key=lambda item: item.x)
    return Pattern(name, tuple(items))


def load_patterns(path: Path, catalog: dict[str, ObstacleDef]) -> list[Pattern] | None:
    """Đọc các pattern, bỏ qua cả pattern nếu có một chỗ sai.

    Trả None nếu cả file không dùng được (thiếu, hỏng, gốc không phải list).
    Khoá lạ (ví dụ "min_level" sau này) được bỏ qua.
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
            if not isinstance(row, dict):
                raise ValueError("not an object {...}")
            patterns.append(parse_pattern(name, row.get("obstacles"), catalog))
        except ValueError as err:
            _warn(f"{path.name}: pattern '{name}' skipped: {err}")
    return patterns


def load_obstacle_data() -> tuple[dict[str, ObstacleDef], list[Pattern]]:
    """Đọc danh mục rồi đọc pattern theo danh mục đó.

    Danh mục không dùng được hoặc rỗng thì dùng DEFAULT_CATALOG.
    Không còn pattern hợp lệ nào thì dùng cả DEFAULT_CATALOG lẫn DEFAULT_PATTERNS.
    """
    catalog = load_catalog(OBSTACLES_DIR / CATALOG_FILE)
    if catalog == {}:
        _warn(f"{CATALOG_FILE}: no valid obstacle, using built-in data")
    catalog = catalog or DEFAULT_CATALOG
    patterns = load_patterns(OBSTACLES_DIR / PATTERNS_FILE, catalog)
    if not patterns:
        _warn("no valid obstacle pattern, using built-in data")
        return DEFAULT_CATALOG, DEFAULT_PATTERNS
    return catalog, patterns
