# habit

A low-friction, shame-free command-line habit tracker, designed with ADHD in mind.
Python 3.8+, standard library only.

## Install

From this folder:

```bash
python -m pip install .     # gives you the `habit` command
```

Using a virtual environment or `pipx install .` avoids "externally managed
environment" errors on some systems.

Or skip installing and run `python -m habit_tracker` from this folder.
(On macOS/Linux the command may be `python3`.)

## Use

```bash
habit add Drink water
habit add Gym --days mon,wed,fri
habit add Plan tomorrow -d weekdays

habit                      # same as `habit check`
habit done water           # part of the name is enough
habit done 1 2             # or numbers
habit done gym --yesterday # forgot to log it? no problem
habit undo water
habit list                 # current, best and total
habit edit 2 --days tue,thu
habit edit 2 --name "Stretch"
habit remove 2
```

`habit check` asks one question: type `1 3`, `a` for all, or press Enter for none.

## How streaks work

- Days a habit isn't scheduled never break its streak.
- Today doesn't count against you while it's still going.
- A missed day starts a new run. Your best and total are kept.
- Changing a schedule recalculates streaks using the new days.

## Data

Saved in `~/.habits.json`. Set `HABIT_FILE` to use another location.
Set `NO_COLOR` to turn colours off.

## Tip

Add `habit` to the end of your `~/.bashrc` or `~/.zshrc` so today's list appears
when you open a terminal. It will prompt you; press Enter to dismiss.

## Tests

```bash
python -m unittest discover -s tests
```
