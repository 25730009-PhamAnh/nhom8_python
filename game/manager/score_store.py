"""Điểm cao: đọc và ghi file data/highscore.json, lỗi thì coi như điểm cao bằng 0.

File này là Python thuần, không dùng pygame và không import Core (quy tắc ở game/events/definitions.py).

Định dạng file: {"high_score": 1250}
"""

import json
import os
import sys
from pathlib import Path

KEY = "high_score"


def _warn(message: str) -> None:
    """In một dòng cảnh báo ra stderr (giống config.py và pattern_bank.py)."""
    print(f"Warning: {message}", file=sys.stderr)


def _is_score(value: object) -> bool:
    """Điểm hợp lệ: `int` không âm (bool là lớp con của int trong Python nên phải loại riêng)."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


class ScoreStore:
    """Đọc và ghi điểm cao vào một file JSON. Không bao giờ ném lỗi ra ngoài.

    `path` là đường dẫn đầy đủ, thường lấy từ `GameConfig.high_score_path`.
    """

    def __init__(self, path: Path) -> None:
        self._path = Path(path)

    def load(self) -> int:
        """Đọc điểm cao đã lưu.

        File chưa có (lần chơi đầu) thì trả 0, không cảnh báo. File hỏng, sai dạng hoặc điểm
        không phải số nguyên không âm thì in cảnh báo rồi trả 0.
        """
        try:
            # utf-8-sig đọc được cả file có BOM (một số trình soạn thảo trên Windows lưu kèm BOM)
            with open(self._path, encoding="utf-8-sig") as file:
                data = json.load(file)
        except FileNotFoundError:
            return 0
        except (OSError, ValueError) as err:  # ValueError gồm cả JSONDecodeError, UnicodeDecodeError
            _warn(f"{self._path.name}: cannot read ({err}), using high score 0")
            return 0
        if not isinstance(data, dict):
            _warn(f'{self._path.name}: must be a JSON object {{"{KEY}": ...}}, using high score 0')
            return 0
        score = data.get(KEY)
        if not _is_score(score):
            _warn(f"{self._path.name}: invalid '{KEY}' {score!r}, using high score 0")
            return 0
        return score

    def save(self, score: int) -> bool:
        """Ghi điểm cao mới. Trả True nếu ghi được; lỗi thì in cảnh báo và trả False.

        Ghi ra file tạm trước rồi mới thay file cũ, nên tắt game giữa chừng cũng không làm hỏng
        file điểm cao đang có.
        """
        if not _is_score(score):
            _warn(f"{self._path.name}: not saved, score must be a non-negative int, got {score!r}")
            return False
        temp = self._path.with_name(self._path.name + ".tmp")
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with open(temp, "w", encoding="utf-8") as file:
                json.dump({KEY: score}, file)
            os.replace(temp, self._path)
        except OSError as err:
            _warn(f"{self._path.name}: cannot save high score ({err})")
            # Dọn file tạm (nếu đã tạo) để không bỏ rác trong data/
            try:
                temp.unlink(missing_ok=True)
            except OSError:
                pass
            return False
        return True
