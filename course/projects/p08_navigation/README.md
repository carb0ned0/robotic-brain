# Project 8: Navigation stack

You will build the planning half of a mobile robot's brain: graph search on a grid map (BFS, Dijkstra, A*), obstacle inflation so a point planner keeps a real robot safe, line-of-sight path shortcutting, an RRT for continuous spaces, and trapezoidal velocity profiles. The demo joins them to the pure-pursuit controller from Module 5 and drives a warehouse robot on three missions. Each task matches a lesson in Module 8.

**File you edit:** `navigate.py` (Tasks 1–9).
**Files you can read but should not edit:** `tests/`, `solution/`, `demo.py`, and `../robolib/plan.py`, which holds the warehouse map (and, once you've finished, reference versions of these functions for the capstone).

## How to work

1. From the `projects` folder, run `python3 check.py p08`. Every task fails at first. That is expected.
2. Read the next docstring, replace the `raise NotImplementedError(...)` line with your code, and run the check again. Add `-v` for details.
3. Draw small grids on paper. The tests use grids written as strings (first string = top row), and most bugs show up on a 5 × 5 example.
4. Stuck for more than 20 minutes? Re-read the lesson section, then peek at `solution/`.

## Tasks

| Task | Lesson | What you write |
|---|---|---|
| 1 | 1 | `neighbors`: 4- and 8-connected moves, without corner cutting |
| 2 | 1 | `bfs`: fewest steps |
| 3 | 1 | `dijkstra`: cheapest path with terrain costs |
| 4 | 2 | `heuristic`: Manhattan, octile, Euclidean |
| 5 | 2 | `astar`: A* with an optional heuristic weight, counting expansions |
| 6 | 2 | `inflate`: grow obstacles by the robot's radius |
| 7 | 3 | `line_of_sight` and `shortcut_path` |
| 8 | 3 | `rrt`: a rapidly-exploring random tree |
| 9 | 3 | `trapezoid_profile`: rest-to-rest speed profile |

## The demo

When all nine tasks pass, run:

```console
python3 p08_navigation/demo.py --open
```

The report in `p08_navigation/out/navigation_report.html` shows:

1. **Three missions in a 12 m × 8 m warehouse**: the inflated map (orange halo), each A* path, its shortcut waypoints, and the path the robot actually drove with pure pursuit.
2. **Speed against time** for each mission, following your trapezoidal profiles.
3. **Every planner on the same mission**: BFS, Dijkstra, A* with and without a heuristic, weighted A* and RRT, with path lengths, expansions and run times.

Add `--solution` to see the finished report.

## Stretch goals

- **A soft costmap.** Instead of a hard inflation, give cells near walls an extra cost that falls off with distance, and plan with `dijkstra(..., cost=...)`. The path should keep to the middle of aisles.
- **Replanning.** Drop a pallet (a new obstacle) on the robot's path halfway through mission 2. Detect that the path is blocked, replan from the current pose and carry on.
- **RRT\*.** Add choose-best-parent and rewiring to your RRT. Plot path length against iterations.
- **Curvature-aware speed.** Slow down before sharp corners so the sideways acceleration v²/R stays below 0.5 m/s².
- **Unknown space.** Plan on the occupancy grid you built in Project 7, treating unknown cells first as blocked, then as free. Which robot reaches more goals?

## Portfolio angle

"Built a navigation stack" is concrete and easy to demo. Show the warehouse figure and the planner comparison table, and be ready to explain why A* with an admissible heuristic is optimal, what inflation does, and why the raw grid path must be smoothed before a controller can follow it. A fair résumé line: "Implemented A*, Dijkstra, BFS and RRT path planners, costmap inflation, path shortcutting and trapezoidal velocity profiles in Python; integrated them with a pure-pursuit controller to drive a simulated warehouse robot collision-free on three missions."
