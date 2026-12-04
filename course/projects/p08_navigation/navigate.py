"""Project 8: a navigation stack, from map to motion (Tasks 1 to 9).

Fill in each function. Delete the `raise NotImplementedError(...)` line and write
your code in its place. Check your work from the projects folder with:

    python3 check.py p08

Conventions for the grid tasks (1 to 7):
  * `cells` is a list of rows, cells[row][col], with 1 (or True) for blocked and
    0 for free: the same layout as GridMap.cells in robolib/world.py. Row 0 is
    at the bottom, but the search code never needs to care.
  * A cell is a tuple (col, row). Anything outside the grid counts as blocked.
  * Paths are lists of cells, starting with the start and ending with the goal.
"""
import heapq
import math
import random


def blocked(cells, cell):
    """True if `cell` is outside the grid or occupied. Provided, not a task."""
    c, r = cell
    return not (0 <= r < len(cells) and 0 <= c < len(cells[0])) or bool(cells[r][c])


def path_cost(path):
    """Total length of a path of cells, in cells (diagonal steps count sqrt 2). Provided."""
    return sum(math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(path, path[1:]))


# ---------------------------------------------------------------- lesson 1: graphs and search

def neighbors(cells, cell, diagonal=True):
    """Task 1 (lesson 1). The free neighbours of `cell`, as a list of (neighbour, step_length).

    The 4 straight moves (left, right, up, down) have length 1. If `diagonal` is True,
    the 4 diagonal moves have length sqrt(2), but a diagonal move is allowed only if
    BOTH of the straight cells it passes between are free (no corner cutting).
    Blocked or outside cells are never returned. Any order is fine.

    On a fully free 3 x 3 grid, neighbors(cells, (1, 1)) has 8 entries, and
    neighbors(cells, (0, 0), diagonal=False) is [((1, 0), 1.0), ((0, 1), 1.0)] in some order.
    """
    raise NotImplementedError("Task 1: neighbors")


def _walk_back(came_from, goal):
    path, cell = [], goal
    while cell is not None:
        path.append(cell)
        cell = came_from[cell]
    return path[::-1]


def bfs(cells, start, goal):
    """Task 2 (lesson 1). Breadth-first search with 4-connected moves.

    Return a path with the fewest steps from start to goal, or None if there is none
    (or if start or goal is blocked). bfs(cells, s, s) is [s].
    Mark a cell as seen when you ADD it to the queue, and record where it came from.
    """
    raise NotImplementedError("Task 2: bfs")


def dijkstra(cells, start, goal, cost=None, diagonal=True):
    """Task 3 (lesson 1). Dijkstra's algorithm. Return (path, total_cost), or (None, math.inf).

    Moving into cell n costs step_length * cost[n_row][n_col], where step_length comes
    from neighbors(). If `cost` is None every multiplier is 1, so the total is the path
    length in cells. Use heapq; stop when the goal is POPPED, not when it is pushed.

    On an empty 5 x 5 grid, dijkstra(cells, (0, 0), (4, 4)) costs 4 * sqrt(2) = 5.657.
    """
    raise NotImplementedError("Task 3: dijkstra")


# ---------------------------------------------------------------- lesson 2: A* and costmaps

def heuristic(a, b, kind="octile"):
    """Task 4 (lesson 2). Estimated cost between cells a and b.

    kind "manhattan": dx + dy
    kind "octile":    max(dx, dy) + (sqrt(2) - 1) * min(dx, dy)
    kind "euclidean": sqrt(dx^2 + dy^2)
    kind "zero":      0 (A* then behaves like Dijkstra)
    where dx, dy are the absolute differences. Raise ValueError for any other kind.

    heuristic((0, 0), (3, 4), "manhattan") -> 7;  "octile" -> 4.2426...;  "euclidean" -> 5.0
    """
    raise NotImplementedError("Task 4: heuristic")


def astar(cells, start, goal, kind="octile", weight=1.0, diagonal=True):
    """Task 5 (lesson 2). A* search. Return (path, cost, expanded), or (None, math.inf, expanded).

    Order the priority queue by f = g + weight * heuristic(cell, goal, kind). Step costs
    come from neighbors() (no terrain costs here). `expanded` is the number of cells
    popped and expanded (count each cell once; count the goal too when it is popped).
    With weight 1 and an admissible heuristic the path must be optimal.

    Tip: push (f, -g, cell) to break ties towards cells closer to the goal.
    """
    raise NotImplementedError("Task 5: astar")


def inflate(cells, radius):
    """Task 6 (lesson 2). Grow the obstacles by `radius` cells (a float).

    Return a NEW grid of 0s and 1s, the same size, in which a cell is blocked if it was
    blocked, or if the distance between its centre and the centre of some blocked cell is
    <= radius. Cells outside the grid do not count as obstacles here. Do not change `cells`.

    inflate([[0, 0, 0], [0, 1, 0], [0, 0, 0]], 1.0) -> [[0, 1, 0], [1, 1, 1], [0, 1, 0]]
    """
    raise NotImplementedError("Task 6: inflate")


# ---------------------------------------------------------------- lesson 3: smoothing, RRT, timing

def line_of_sight(cells, a, b):
    """Task 7 (lesson 3), part 1. True if the straight segment between the CENTRES of cells
    a and b crosses only free cells. Check points along the segment every 0.1 cells
    (including both ends): the point (x, y), in cell units measured from the grid's
    corner, lies in cell (floor(x), floor(y)), and the centre of cell (c, r) is
    (c + 0.5, r + 0.5).
    """
    raise NotImplementedError("Task 7: line_of_sight")


def shortcut_path(cells, path):
    """Task 7 (lesson 3), part 2. Remove zigzags from a path of cells.

    Start with the first cell. From the current cell, jump to the FURTHEST later cell of
    the path that is in line_of_sight; repeat from there until you reach the last cell.
    Return the list of kept cells. A path of 0, 1 or 2 cells is returned unchanged
    (as a new list).
    """
    raise NotImplementedError("Task 7: shortcut_path")


def rrt(segment_free, start, goal, bounds, rng=random, step=0.5, goal_bias=0.1, max_iter=5000):
    """Task 8 (lesson 3). A rapidly-exploring random tree in a continuous 2-D space.

    segment_free(p, q) -> True if the straight segment from point p to point q is
    collision-free. bounds = (xmin, xmax, ymin, ymax). Points are (x, y) tuples.

    Repeat up to max_iter times:
      1. With probability goal_bias (rng.random() < goal_bias) the sample is the goal;
         otherwise it is (rng.uniform(xmin, xmax), rng.uniform(ymin, ymax)).
      2. Find the tree node nearest to the sample.
      3. new = the point at distance min(step, d) from that node towards the sample.
      4. If segment_free(node, new), add new with that node as its parent.
      5. If new is within `step` of the goal and segment_free(new, goal), add the goal
         (parent: new) and return the path from start to goal as a list of points.
    Return None if max_iter runs out.
    """
    raise NotImplementedError("Task 8: rrt")


def trapezoid_profile(length, v_max, a_max, dt=0.1):
    """Task 9 (lesson 3). A rest-to-rest trapezoidal velocity profile over `length` metres.

    Return a list of (t, s, v) samples at t = 0, dt, 2 dt, ... and a final sample at the
    exact end time T, where s is the distance travelled and v the speed:
      * accelerate at a_max until v_max, cruise, then brake at a_max to stop at `length`;
      * if length < v_max^2 / a_max the profile is a triangle with peak sqrt(a_max * length).
    The first sample is (0, 0, 0) and the last is (T, length, 0). Every v is <= v_max.
    A length of 0 gives [(0.0, 0.0, 0.0)].

    trapezoid_profile(10, 1.0, 0.5)[-1] -> (12.0, 10.0, 0.0)
    """
    raise NotImplementedError("Task 9: trapezoid_profile")
