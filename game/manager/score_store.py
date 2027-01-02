"""Điểm cao, lưu trong game/data/highscore.json dạng {"high_score": 1250}."""

import json
import os
import sys
from pathlib import Path

HIGH_SCORE_KEY = "high_score"


def _warn(message: str) -> None:
    print(f"Warning: {message}", file=sys.stderr)


def _is_score(value: object) -> bool:
    """Điểm hợp lệ: `int` không âm, không tính `bool`."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


class ScoreStore:
    """Đọc và ghi điểm cao vào một file JSON. Không bao giờ ném lỗi ra ngoài."""

    def __init__(self, path: Path) -> None:
        self._path = Path(path)

    def load(self) -> int:
        """Điểm cao đã lưu; file chưa có thì 0, file hỏng thì in cảnh báo rồi cũng trả 0."""
        try:
            # utf-8-sig đọc được cả file có BOM (hay gặp trên Windows)
            with open(self._path, encoding="utf-8-sig") as file:
                data = json.load(file)
        except FileNotFoundError:
            return 0
        except (OSError, ValueError) as error:  # ValueError gồm cả JSONDecodeError, UnicodeDecodeError
            _warn(f"{self._path.name}: cannot read ({error}), using high score 0")
            return 0
        if not isinstance(data, dict):
            _warn(f'{self._path.name}: must be a JSON object {{"{HIGH_SCORE_KEY}": ...}}, using high score 0')
            return 0
        score = data.get(HIGH_SCORE_KEY)
        if not _is_score(score):
            _warn(f"{self._path.name}: invalid '{HIGH_SCORE_KEY}' {score!r}, using high score 0")
            return 0
        return score

    def save(self, score: int) -> bool:
        """Ghi điểm cao mới. Trả False nếu không ghi được.

        Ghi ra file tạm rồi mới thay file cũ, để tắt game giữa chừng không làm hỏng file đang có.
        """
        if not _is_score(score):
            _warn(f"{self._path.name}: not saved, score must be a non-negative int, got {score!r}")
            return False
        temp_path = self._path.with_name(self._path.name + ".tmp")
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with open(temp_path, "w", encoding="utf-8") as file:
                json.dump({HIGH_SCORE_KEY: score}, file)
            os.replace(temp_path, self._path)
        except OSError as error:
            _warn(f"{self._path.name}: cannot save high score ({error})")
            try:
                temp_path.unlink(missing_ok=True)
            except OSError:
                pass
            return False
        return True
