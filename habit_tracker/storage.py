"""JSON persistence with atomic writes."""

from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import List

from .models import Habit


class StorageError(Exception):
    """The data file exists but cannot be read."""


def data_path() -> Path:
    """Data file location; override with the ``HABIT_FILE`` variable."""
    override = os.environ.get("HABIT_FILE")
    return Path(override).expanduser() if override else Path.home() / ".habits.json"


def load(path: Path) -> List[Habit]:
    """Read all habits. A missing file means no habits yet."""
    if not path.exists():
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        return [Habit.from_dict(item) for item in raw["habits"]]
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise StorageError(
            f"I couldn't read {path} ({exc}). Your file has not been changed."
        ) from exc


def save(path: Path, habits: List[Habit]) -> None:
    """Write via a temp file so an interrupted save can't corrupt the data."""
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {"version": 1, "habits": [h.to_dict() for h in habits]}
    fd, tmp = tempfile.mkstemp(dir=path.parent, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as handle:
            json.dump(payload, handle, indent=2)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
