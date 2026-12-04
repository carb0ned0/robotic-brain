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

1. **Robot toolkit warm-up** (Module 1, about 5 h). Small functions, a Robot class and a sensor-log parser, all test-driven. Folder: `p01_python_toolkit/`
2. **robomath: your maths library** (Module 2, about 5 h). Vectors, rotations, transforms, gradients and Gaussian statistics from scratch. Folder: `p02_robomath/`
3. **Diff-drive simulator and odometry** (Module 3, about 5 h). Simulate a two-wheeled robot and measure how odometry drifts. Folder: `p03_diffdrive/`
4. **An arm that draws** (Module 4, about 5 h). Forward and inverse kinematics for a two-link arm that traces shapes. *Arrives in a later update.*
5. **PID and pure pursuit** (Module 5, about 6 h). A PID controller with anti-windup, then a robot that follows a path. *Arrives in a later update.*
6. **Kalman sensor fusion** (Module 6, about 6 h). Fuse wheel odometry and GPS with a Kalman filter and measure the gain. *Arrives in a later update.*
7. **Localization and mapping** (Module 7, about 7 h). Monte Carlo localization with a lidar, plus an occupancy grid mapper. *Arrives in a later update.*
8. **Navigation stack** (Module 8, about 6 h). A*, path smoothing and pure pursuit: from map to motion. *Arrives in a later update.*
9. **Machine learning on robot data** (Module 9, about 6 h). Regression and classification from scratch on sensor data. *Arrives in a later update.*
10. **Autograd and MLP** (Module 10, about 7 h). Your own automatic differentiation engine and a lidar obstacle classifier. *Arrives in a later update.*
11. **Robot vision** (Module 11, about 6 h). Find the red box by colour, then train a tiny CNN to recognise shapes. *Arrives in a later update.*
12. **Tiny GPT** (Module 12, about 8 h). A BPE tokenizer and a small transformer trained on robot commands. *Arrives in a later update.*
13. **RAG engine** (Module 13, about 6 h). Search and answer questions over a robot manual, with an evaluation harness. *Arrives in a later update.*
14. **Robot agent** (Module 14, about 7 h). An agent loop with tools, guardrails and evals that drives a simulated robot. *Arrives in a later update.*
15. **Learning to balance** (Module 15, about 6 h). Q-learning in a gridworld and policy gradients on a cart-pole. *Arrives in a later update.*
16. **Behaviour cloning on a mini-ROS** (Module 16, about 7 h). Learn to drive from demonstrations, fix it with DAgger, wire it as nodes. *Arrives in a later update.*
17. **Warehouse Rover** (Capstone, about 15 h). Commands in, deliveries out: the whole robot brain, evaluated. *Arrives in a later update.*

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
