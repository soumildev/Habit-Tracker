import unittest
from datetime import date, timedelta

from habit_tracker.models import Habit
from habit_tracker.streaks import best_streak, current_streak

TODAY = date(2026, 1, 9)  # a Friday


def make(*days_ago, schedule=range(7)):
    done = {TODAY - timedelta(days=n) for n in days_ago}
    return Habit(1, "Test", date(2026, 1, 1), list(schedule), done)


class StreakTests(unittest.TestCase):
    def test_no_completions(self):
        self.assertEqual(current_streak(make(), TODAY), 0)

    def test_today_not_done_yet_keeps_streak(self):
        self.assertEqual(current_streak(make(1, 2), TODAY), 2)

    def test_missed_day_resets_current_but_keeps_best(self):
        habit = make(0, 2, 3, 4)
        self.assertEqual(current_streak(habit, TODAY), 1)
        self.assertEqual(best_streak(habit, TODAY), 3)

    def test_unscheduled_days_do_not_break(self):
        habit = make(0, 2, 4, schedule=[0, 2, 4])  # Mon, Wed, Fri
        self.assertEqual(current_streak(habit, TODAY), 3)


if __name__ == "__main__":
    unittest.main()
