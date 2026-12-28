"""Streak calculations.

Rules: unscheduled days never break a streak, and today never breaks one
while it is still in progress.
"""

from __future__ import annotations

from datetime import date, timedelta

from .models import Habit


def current_streak(habit: Habit, today: date) -> int:
    """Check-ins in the unbroken run ending today."""
    if not habit.done:
        return 0
    first, day, count = min(habit.done), today, 0
    while day >= first:
        if day in habit.done:
            count += 1
        elif habit.is_scheduled(day) and day != today:
            break
        day -= timedelta(days=1)
    return count


def best_streak(habit: Habit, today: date) -> int:
    """Longest run ever."""
    if not habit.done:
        return 0
    day, run, best = min(habit.done), 0, 0
    while day <= today:
        if day in habit.done:
            run += 1
            best = max(best, run)
        elif habit.is_scheduled(day) and day != today:
            run = 0
        day += timedelta(days=1)
    return best
