"""Terminal output: colour, symbols and encouraging messages."""

from __future__ import annotations

import os
import random
import sys
from datetime import date, timedelta

from .models import Habit
from .streaks import current_streak

CHEERS = ("Nice one!", "Done and dusted!", "That counts!", "Look at you go!",
          "One more in the bag!", "Brain, meet dopamine.")
MILESTONES = {3: "3 in a row, momentum!", 7: "7 in a row!",
              14: "14 in a row, this is sticking.", 30: "30 in a row. Huge.",
              100: "100 in a row. Legendary."}


def _supports(text: str) -> bool:
    try:
        text.encode(sys.stdout.encoding or "ascii")
        return True
    except (UnicodeEncodeError, LookupError):
        return False


def symbol(fancy: str, plain: str) -> str:
    """Use ``fancy`` only if the terminal can print it."""
    return fancy if _supports(fancy) else plain


def color(text: str, code: str) -> str:
    """ANSI colour, disabled for pipes and when ``NO_COLOR`` is set."""
    if "NO_COLOR" in os.environ or not sys.stdout.isatty():
        return text
    return f"\033[{code}m{text}\033[0m"


def streak_label(habit: Habit, today: date) -> str:
    """Short, never-negative status shown next to a habit."""
    streak = current_streak(habit, today)
    if streak:
        return color(f"{symbol('🔥', '*')} {streak}", "33")
    if habit.done:
        return color("ready for a fresh start", "36")
    return color("new", "36")


def celebrate(habit: Habit, day: date, today: date) -> str:
    """Reward line printed after a check-in."""
    streak = current_streak(habit, today)
    if streak in MILESTONES:
        message = f"{symbol('🎉', '**')} {MILESTONES[streak]}"
    elif streak == 1 and len(habit.done) > 1:
        message = "Welcome back. Starting again is the skill."
    else:
        message = random.choice(CHEERS)
    tick = color(symbol("✔", "[x]"), "32")
    when = " (yesterday)" if day == today - timedelta(days=1) else ""
    return f"{tick} {habit.name}{when}  {message}"


def progress_bar(done: int, total: int, width: int = 20) -> str:
    """Visual progress for today's scheduled habits."""
    filled = round(width * done / total) if total else 0
    bar = symbol("█", "#") * filled + symbol("░", "-") * (width - filled)
    return f"{color(bar, '32')} {done}/{total}"
