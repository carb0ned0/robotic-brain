# Build a Robot Brain: projects

Hands-on builds that go with the course. Each one turns a module's ideas into working code you can test, run and show people. Everything uses only the Python standard library: there is nothing to install, and everything works offline.

**You need:** Python 3.9 or newer. Check with `python3 --version` (Windows: `py --version`). Module 1, Lesson 1 shows how to install it.

## Running the checker

Open a terminal **in this `projects` folder** and run:

```console
python3 check.py --list           list the projects in this download
python3 check.py p01              test YOUR code for Project 1
python3 check.py p01 -v           the same, with full details of each failure
python3 check.py p01 --solution   test the reference solution instead
python3 check.py --all            test every project
```

On Windows, type `py` instead of `python3`. On some Macs and Linux machines, `python` works too.

The checker prints one line per task, `[PASS]` or `[FAIL]`, then tells you what to do next. A task that shows "not started yet" still has its `raise NotImplementedError` line: that is your starting point.

## Inside each project folder

| Path | What it is |
|---|---|
| `README.md` | the brief: tasks, how to run, stretch goals, portfolio angle (also inside `course.html`) |
| starter `.py` files | the code you complete: every task is a function or class with a docstring and a TODO |
| `tests/` | the checks `check.py` runs. Reading them is allowed and often helpful |
| `solution/` | the reference solution. Try properly first; then compare, because there is always more than one good answer |
| `demo.py` | runs your code on a bigger example and writes an HTML report with charts to `out/` |
| `data/` | sample data the project uses, if any |

Run a demo from this folder with `python3 p01_python_toolkit/demo.py`. Add `--solution` to see what the finished project produces, and `--open` to open the report in your browser.

## The projects

{{PROJECT_TABLE}}

## robolib: shared helpers

`robolib/` holds code that several projects share, so you can focus on the interesting part:

- `robolib.plot` draws line charts, scatter plots, paths, robot poses and heatmaps as SVG and saves them in a standalone HTML page. This replaces matplotlib, which is not part of the standard library.
- More parts arrive with later projects: vectors and matrices, a grid world with simulated lidar, and a differential-drive robot. Later projects can also use the reference versions of earlier parts, so one unfinished project never blocks the next.

## When you are stuck

1. Run the checker with `-v` and read the first failure carefully: it shows what your code returned and what was expected.
2. Try your function by hand: start `python3` in the project folder, then `from toolkit import *` and call it.
3. Add `print()` calls to see what is happening inside your code.
4. Re-read the lesson section the task points to.
5. Only then open `solution/`. Read it, close it, and write your own version from memory.
