# Project 1: Robot toolkit warm-up

You will write ten small pieces of real robot software: battery maths, an obstacle-distance check, smoothing, a `Robot` class that remembers where it has been, and a sensor-log parser. Each task matches a lesson in Module 1, so do the tasks as you finish each lesson.

**Files you edit:** `toolkit.py` (Tasks 1–7), `robot.py` (Task 8), `logtools.py` (Tasks 9–10).
**Files you can read but should not edit:** `tests/` (the checks), `solution/` (reference answers), `demo.py`, `data/sensor_log.csv`.

## How to work

1. Open a terminal in the `projects` folder and run `python3 check.py p01`. Every task fails at first. That is expected.
2. Open the file for the next task in IDLE or any editor. Read the docstring: it says exactly what the function must return, with examples.
3. Replace the `raise NotImplementedError(...)` line with your code.
4. Run `python3 check.py p01` again. Repeat until the task shows `[PASS]`. Add `-v` to see the full details of a failure.
5. Stuck for more than 20 minutes? Re-read the lesson section, test your function at the `>>>` prompt (`from toolkit import *`), and only then peek at `solution/`.

## Tasks

| Task | Lesson | What you write |
|---|---|---|
| 1 | 1 | `battery_runtime_hours(capacity_mah, draw_ma, reserve)`: hours of running time |
| 2 | 1 | `format_duration(hours)`: text such as `"3 h 20 min"` |
| 3 | 2 | `speed_command(distance)`: `"stop"`, `"slow"` or `"cruise"` |
| 4 | 2 | `count_close(readings, threshold)`: how many valid readings are close |
| 5 | 3 | `moving_average(values, window)`: smooth a noisy signal |
| 6 | 3 | `closest_obstacle(scan)`: `(index, distance)` of the nearest valid reading |
| 7 | 3 | `summarize(readings)`: a dictionary of count, min, max and mean |
| 8 | 4 | the `Robot` class: position, heading, battery, odometer and history |
| 9 | 5 | `parse_log(path)`: read a CSV log, skipping and counting bad lines |
| 10 | 5 | `write_report(rows, bad_count, path)`: write a JSON summary |

## The demo

When all ten tasks pass, run:

```console
python3 p01_python_toolkit/demo.py --open
```

It reads a 60-second log from a robot that approaches a wall, turns, passes a box and docks, then writes `p01_python_toolkit/out/sensor_report.html` with three charts: raw and smoothed distance, battery, and the path of a `Robot` object driving a spiral. Add `--solution` to see the finished report before you are done.

## Stretch goals

- Add a `median_filter(values, window)` to `toolkit.py` and plot it in the demo next to the moving average. Which handles the glitches better?
- Make `parse_log` also return the line numbers of the bad lines.
- Give `Robot` a `go_to(x, y)` method (turn to face the point, then drive to it). Use `math.atan2` and `math.hypot`.
- Write three tests of your own for any function and add them to `tests/test_toolkit.py`.

## Portfolio angle

Put this project in a Git repository with a short README of your own: what it does, a screenshot of the report, and how to run the tests. "Tested Python toolkit for parsing and analysing robot sensor logs" is a modest but honest first entry, and it shows employers you test your code.
