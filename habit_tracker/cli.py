"""Command-line interface."""

from __future__ import annotations

import argparse
import re
import sys
from datetime import date, timedelta
from pathlib import Path
from typing import List, Optional

from . import storage, ui
from .models import Habit, describe_days, parse_days
from .streaks import best_streak, current_streak


class UserError(Exception):
    """A problem the user can fix; shown without a traceback."""


def find(habits: List[Habit], query: str) -> Habit:
    """Look a habit up by id, exact name, or unique part of its name."""
    text = query.strip().lower()
    matches = [h for h in habits if text in (str(h.id), h.name.lower())]
    if not matches and text and not text.isdigit():
        matches = [h for h in habits if text in h.name.lower()]
    if len(matches) == 1:
        return matches[0]
    if matches:
        options = ", ".join(f"{h.id}={h.name}" for h in matches)
        raise UserError(f"'{query}' matches several: {options}. Use the number.")
    raise UserError(f"No habit matches '{query}'. See them with: habit list")


def today_view(habits: List[Habit], today: date) -> List[Habit]:
    """Print today's progress and return the habits still pending."""
    if not habits:
        print('No habits yet. Start tiny: habit add "Drink water"')
        return []
    due = [h for h in habits if h.is_scheduled(today)]
    pending = [h for h in due if today not in h.done]
    if not due:
        print("Nothing scheduled today. Enjoy the breather.")
        return []
    print(f"{today:%A, %d %b}  {ui.progress_bar(len(due) - len(pending), len(due))}")
    for habit in pending:
        print(f"  {habit.id:>2}. {habit.name}  {ui.streak_label(habit, today)}")
    if not pending:
        print(ui.color("All done for today. " + ui.symbol("🌟", "*"), "32"))
    return pending


def mark(habits: List[Habit], targets: List[Habit], day: date,
         today: date, path: Path) -> None:
    """Record completions, save once, then celebrate."""
    fresh = [h for h in targets if day not in h.done]
    for habit in fresh:
        habit.done.add(day)
    storage.save(path, habits)
    for habit in targets:
        if habit in fresh:
            print(ui.celebrate(habit, day, today))
        else:
            print(f"{habit.name} was already checked off. Still counts.")


def cmd_check(habits: List[Habit], today: date, path: Path) -> None:
    """One prompt to tick off any number of pending habits."""
    pending = today_view(habits, today)
    if not pending:
        return
    if not sys.stdin.isatty():
        return
    while True:
        try:
            answer = input("\nDone which? (numbers, a = all, Enter = none): ")
        except (EOFError, KeyboardInterrupt):
            print("\nNo worries. See you later.")
            return
        words = answer.lower().replace(",", " ").split()
        if not words:
            print("All good. They'll be here when you're ready.")
            return
        if words == ["a"]:
            chosen = pending
        else:
            by_id = {str(h.id): h for h in pending}
            if any(w not in by_id for w in words):
                print("Use the numbers shown above, or a, or just Enter.")
                continue
            chosen = [by_id[w] for w in dict.fromkeys(words)]
        mark(habits, chosen, today, today, path)
        left = len(pending) - len(chosen)
        print(f"{left} left, no rush." if left else "That's everything today!")
        return


def cmd_list(habits: List[Habit], today: date) -> None:
    """Show every habit with its schedule and stats."""
    if not habits:
        today_view(habits, today)
    for h in habits:
        print(f"{h.id:>2}. {h.name}  [{describe_days(h.days)}]  "
              f"now {current_streak(h, today)}, best {best_streak(h, today)}, "
              f"total {len(h.done)}")


FILLER = {"a", "an", "the", "and", "i", "my", "to", "of", "for", "at", "in",
          "on", "did", "some", "today", "yesterday"}
NEGATIONS = re.compile(
    r"\b(not|no|never|skip|skipped|missed|forgot|cannot|cant|wont|dont|didnt|"
    r"couldnt|havent|wasnt)\b|n['\u2019]t\b")


def handle_log(habits: List[Habit], text: str, today: date, path: Path) -> None:
    """Check off the habits mentioned in freeform text.

    Full habit names are matched first, then a single habit sharing a word
    with what is left. Nothing is recorded if the text is unclear.
    """
    rest = " ".join(text.lower().split())
    targets: List[Habit] = []
    for habit in sorted(habits, key=lambda h: len(h.name), reverse=True):
        name = " ".join(habit.name.lower().split())
        pattern = rf"(?<!\w){re.escape(name)}(?!\w)"
        if re.search(pattern, rest):
            targets.append(habit)
            rest = re.sub(pattern, " ", rest)

    if NEGATIONS.search(rest):
        raise UserError("Sounds like that one didn't happen, so I logged nothing. "
                        "That's okay.")

    words = set(re.findall(r"\w+", rest)) - FILLER
    partial = [h for h in habits if h not in targets
               and words & (set(re.findall(r"\w+", h.name.lower())) - FILLER)]
    if len(partial) > 1:
        options = ", ".join(f"{h.id}={h.name}" for h in partial)
        raise UserError(f"Not sure which you mean: {options}. "
                        "Nothing logged; try: habit done <number>")
    targets += partial
    if not targets:
        raise UserError("I couldn't match that to a habit. See them with: habit list")

    yesterday = re.search(r"\byesterday\b", rest)
    day = today - timedelta(days=1) if yesterday else today
    mark(habits, targets, day, today, path)


def build_parser() -> argparse.ArgumentParser:
    """Define commands. Running ``habit`` alone means ``habit check``."""
    parser = argparse.ArgumentParser(
        prog="habit", description="A shame-free habit tracker.")
    sub = parser.add_subparsers(dest="command", metavar="command")

    sub.add_parser("check", help="today's habits (default)")
    sub.add_parser("list", help="all habits and streaks")

    add = sub.add_parser("add", help="add a habit")
    add.add_argument("name", nargs="+")
    add.add_argument("-d", "--days", default="daily",
                     help="daily, weekdays, weekends, or mon,wed,fri")

    for name, text in (("done", "check off habits"), ("undo", "remove a check")):
        cmd = sub.add_parser(name, help=text)
        cmd.add_argument("habits", nargs="+", help="number or part of name")
        cmd.add_argument("-y", "--yesterday", action="store_true")

    log = sub.add_parser("log", help="check off habits from plain text")
    log.add_argument("text", nargs="+", help="e.g. drank water yesterday")

    edit = sub.add_parser("edit", help="rename or reschedule")
    edit.add_argument("habit")
    edit.add_argument("-n", "--name")
    edit.add_argument("-d", "--days")

    remove = sub.add_parser("remove", help="delete a habit and its history")
    remove.add_argument("habit")
    remove.add_argument("-f", "--force", action="store_true",
                        help="don't ask for confirmation")
    return parser


def run(args: argparse.Namespace, today: date, path: Path) -> None:
    """Execute one parsed command."""
    habits = storage.load(path)
    command = args.command or "check"

    if command == "check":
        cmd_check(habits, today, path)
    elif command == "list":
        cmd_list(habits, today)
    elif command == "add":
        name = " ".join(args.name).strip()
        if not name:
            raise UserError("Give the habit a name.")
        if any(h.name.lower() == name.lower() for h in habits):
            raise UserError(f"You already have '{name}'.")
        new_id = max((h.id for h in habits), default=0) + 1
        habits.append(Habit(new_id, name, today, parse_days(args.days)))
        storage.save(path, habits)
        print(f"Added #{new_id}: {name} ({describe_days(habits[-1].days)})")
    elif command in ("done", "undo"):
        # Resolve every name before changing anything.
        targets = list({h.id: h for h in
                        (find(habits, q) for q in args.habits)}.values())
        day = today - timedelta(days=1) if args.yesterday else today
        if command == "done":
            mark(habits, targets, day, today, path)
        else:
            for habit in targets:
                habit.done.discard(day)
            storage.save(path, habits)
            print("Unchecked: " + ", ".join(h.name for h in targets))
    elif command == "log":
        handle_log(habits, " ".join(args.text), today, path)
    elif command == "edit":
        habit = find(habits, args.habit)
        if args.name is None and args.days is None:
            raise UserError("Nothing to change. Use --name or --days.")
        if args.days is not None:
            habit.days = parse_days(args.days)
        if args.name is not None:
            new_name = args.name.strip()
            if not new_name or any(h is not habit and
                                   h.name.lower() == new_name.lower()
                                   for h in habits):
                raise UserError("That name is empty or already taken.")
            habit.name = new_name
        storage.save(path, habits)
        print(f"Updated: {habit.name} ({describe_days(habit.days)})")
    elif command == "remove":
        habit = find(habits, args.habit)
        if not args.force:
            try:
                reply = input(f"Delete '{habit.name}' and its history? [y/N] ")
            except (EOFError, KeyboardInterrupt):
                reply = ""
            if reply.strip().lower() != "y":
                print("Kept it.")
                return
        habits.remove(habit)
        storage.save(path, habits)
        print(f"Removed {habit.name}. Making room is fine.")


def main(argv: Optional[List[str]] = None) -> int:
    """Entry point. Returns the process exit code."""
    args = build_parser().parse_args(argv)
    try:
        run(args, date.today(), storage.data_path())
    except (UserError, ValueError, storage.StorageError, OSError) as exc:
        print(exc, file=sys.stderr)
        return 1
    return 0
