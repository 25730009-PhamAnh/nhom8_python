"""Điểm cao của từng cấp, lưu trong game/data/highscore.json dạng {"high_scores": {"A1": 1250, ...}}."""

import json
import os
import sys
from pathlib import Path

from game.events.definitions import LEVELS

HIGH_SCORES_KEY = "high_scores"


def _warn(message: str) -> None:
    print(f"Warning: {message}", file=sys.stderr)


def _is_score(value: object) -> bool:
    """Điểm hợp lệ: `int` không âm, không tính `bool`."""
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


class ScoreStore:
    """Đọc và ghi điểm cao vào một file JSON. Không bao giờ ném lỗi ra ngoài."""

    def __init__(self, path: Path) -> None:
        self._path = Path(path)

    def load(self) -> dict[str, int]:
        """Điểm cao của mọi cấp. Cấp nào chưa có điểm, hoặc điểm sai, thì 0; file hỏng thì mọi cấp đều 0."""
        high_scores = dict.fromkeys(LEVELS, 0)
        try:
            # utf-8-sig đọc được cả file có BOM (hay gặp trên Windows)
            with open(self._path, encoding="utf-8-sig") as file:
                data = json.load(file)
        except FileNotFoundError:
            return high_scores
        except (OSError, ValueError) as error:  # ValueError gồm cả JSONDecodeError, UnicodeDecodeError
            _warn(f"{self._path.name}: cannot read ({error}), using high score 0")
            return high_scores
        saved_scores = data.get(HIGH_SCORES_KEY) if isinstance(data, dict) else None
        if not isinstance(saved_scores, dict):  # gồm cả file kiểu cũ, chỉ có một điểm chung cho mọi cấp
            _warn(f'{self._path.name}: no "{HIGH_SCORES_KEY}" object with a score per level, using high score 0')
            return high_scores
        for level in LEVELS:
            score = saved_scores.get(level, 0)
            if _is_score(score):
                high_scores[level] = score
            else:
                _warn(f"{self._path.name}: invalid high score {score!r} for {level}, using 0")
        return high_scores

    def save(self, high_scores: dict[str, int]) -> bool:
        """Ghi điểm cao của mọi cấp. Trả False nếu không ghi được.

        Ghi ra file tạm rồi mới thay file cũ, để tắt game giữa chừng không làm hỏng file đang có.
        """
        if not all(_is_score(score) for score in high_scores.values()):
            _warn(f"{self._path.name}: not saved, scores must be non-negative ints, got {high_scores!r}")
            return False
        temp_path = self._path.with_name(self._path.name + ".tmp")
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            with open(temp_path, "w", encoding="utf-8") as file:
                json.dump({HIGH_SCORES_KEY: high_scores}, file)
            os.replace(temp_path, self._path)
        except OSError as error:
            _warn(f"{self._path.name}: cannot save high scores ({error})")
            try:
                temp_path.unlink(missing_ok=True)
            except OSError:
                pass
            return False
        return True
