"""Habit data model and schedule parsing."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from typing import Any, Dict, List, Set

DAY_NAMES = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
ALIASES = {
    "daily": list(range(7)),
    "weekdays": list(range(5)),
    "weekends": [5, 6],
}


def parse_days(text: str) -> List[int]:
    """Turn ``"mon,wed,fri"`` (or ``daily``/``weekdays``/``weekends``) into
    weekday numbers, where Monday is 0.

    Raises:
        ValueError: if any part is not a recognised day.
    """
    days: Set[int] = set()
    for part in text.lower().replace(",", " ").split():
        if part in ALIASES:
            days.update(ALIASES[part])
        elif part[:3] in DAY_NAMES and _is_day_word(part):
            days.add(DAY_NAMES.index(part[:3]))
        else:
            raise ValueError(
                f"I don't know the day '{part}'. Try mon,wed,fri or daily, "
                "weekdays, weekends."
            )
    if not days:
        raise ValueError("Pick at least one day.")
    return sorted(days)


def _is_day_word(word: str) -> bool:
    """True for a short or full day name such as ``thu``, ``thurs``, ``thursday``."""
    full = ("monday", "tuesday", "wednesday", "thursday",
            "friday", "saturday", "sunday")
    return len(word) >= 3 and any(name.startswith(word) for name in full)


def describe_days(days: List[int]) -> str:
    """Human-readable form of a list of weekday numbers."""
    for name, value in ALIASES.items():
        if days == value:
            return name
    return ",".join(DAY_NAMES[d] for d in days)


@dataclass
class Habit:
    """One habit and the dates on which it was completed."""

    id: int
    name: str
    created: date
    days: List[int] = field(default_factory=lambda: list(range(7)))
    done: Set[date] = field(default_factory=set)

    def is_scheduled(self, day: date) -> bool:
        """Whether the habit is planned for ``day``."""
        return day.weekday() in self.days

    def to_dict(self) -> Dict[str, Any]:
        """Serialise to JSON-friendly types."""
        return {
            "id": self.id,
            "name": self.name,
            "created": self.created.isoformat(),
            "days": self.days,
            "done": sorted(d.isoformat() for d in self.done),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Habit":
        """Inverse of :meth:`to_dict`."""
        return cls(
            id=int(data["id"]),
            name=str(data["name"]),
            created=date.fromisoformat(data["created"]),
            days=[int(d) for d in data["days"]],
            done={date.fromisoformat(d) for d in data["done"]},
        )
