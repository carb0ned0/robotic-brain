"""Reference planning code (Module 8), for later projects and the capstone.

These are the reference versions of Project 8's functions: grid search (BFS, Dijkstra,
A*), obstacle inflation, line-of-sight shortcutting, RRT and trapezoidal velocity
profiles. Grids are lists of rows, cells[row][col], 1 = blocked; cells are (col, row).

warehouse_map() builds the 12 m x 8 m warehouse used by Project 8 and the capstone.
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
    """The free neighbours of `cell`, as a list of (neighbour, step_length).

    The 4 straight moves (left, right, up, down) have length 1. If `diagonal` is True,
    the 4 diagonal moves have length sqrt(2), but a diagonal move is allowed only if
    BOTH of the straight cells it passes between are free (no corner cutting).
    Blocked or outside cells are never returned. Any order is fine.

    On a fully free 3 x 3 grid, neighbors(cells, (1, 1)) has 8 entries, and
    neighbors(cells, (0, 0), diagonal=False) is [((1, 0), 1.0), ((0, 1), 1.0)] in some order.
    """
    c, r = cell
    out = []
    for dc, dr in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        if not blocked(cells, (c + dc, r + dr)):
            out.append(((c + dc, r + dr), 1.0))
    if diagonal:
        for dc, dr in ((1, 1), (1, -1), (-1, 1), (-1, -1)):
            if not blocked(cells, (c + dc, r + dr)) and not blocked(cells, (c + dc, r)) \
                    and not blocked(cells, (c, r + dr)):
                out.append(((c + dc, r + dr), math.sqrt(2)))
    return out


def _walk_back(came_from, goal):
    path, cell = [], goal
    while cell is not None:
        path.append(cell)
        cell = came_from[cell]
    return path[::-1]


def bfs(cells, start, goal):
    """Breadth-first search with 4-connected moves.

    Return a path with the fewest steps from start to goal, or None if there is none
    (or if start or goal is blocked). bfs(cells, s, s) is [s].
    Mark a cell as seen when you ADD it to the queue, and record where it came from.
    """
    if blocked(cells, start) or blocked(cells, goal):
        return None
    from collections import deque
    came_from = {start: None}
    queue = deque([start])
    while queue:
        cell = queue.popleft()
        if cell == goal:
            return _walk_back(came_from, goal)
        for nb, _ in neighbors(cells, cell, diagonal=False):
            if nb not in came_from:
                came_from[nb] = cell
                queue.append(nb)
    return None


def dijkstra(cells, start, goal, cost=None, diagonal=True):
    """Dijkstra's algorithm. Return (path, total_cost), or (None, math.inf).

    Moving into cell n costs step_length * cost[n_row][n_col], where step_length comes
    from neighbors(). If `cost` is None every multiplier is 1, so the total is the path
    length in cells. Use heapq; stop when the goal is POPPED, not when it is pushed.

    On an empty 5 x 5 grid, dijkstra(cells, (0, 0), (4, 4)) costs 4 * sqrt(2) = 5.657.
    """
    if blocked(cells, start) or blocked(cells, goal):
        return None, math.inf
    g, came_from = {start: 0.0}, {start: None}
    frontier, done = [(0.0, start)], set()
    while frontier:
        gc, cell = heapq.heappop(frontier)
        if cell in done:
            continue
        done.add(cell)
        if cell == goal:
            return _walk_back(came_from, goal), gc
        for nb, step in neighbors(cells, cell, diagonal):
            new = gc + step * (1.0 if cost is None else cost[nb[1]][nb[0]])
            if new < g.get(nb, math.inf):
                g[nb], came_from[nb] = new, cell
                heapq.heappush(frontier, (new, nb))
    return None, math.inf


# ---------------------------------------------------------------- lesson 2: A* and costmaps

def heuristic(a, b, kind="octile"):
    """Estimated cost between cells a and b.

    kind "manhattan": dx + dy
    kind "octile":    max(dx, dy) + (sqrt(2) - 1) * min(dx, dy)
    kind "euclidean": sqrt(dx^2 + dy^2)
    kind "zero":      0 (A* then behaves like Dijkstra)
    where dx, dy are the absolute differences. Raise ValueError for any other kind.

    heuristic((0, 0), (3, 4), "manhattan") -> 7;  "octile" -> 4.2426...;  "euclidean" -> 5.0
    """
    dx, dy = abs(a[0] - b[0]), abs(a[1] - b[1])
    if kind == "manhattan":
        return dx + dy
    if kind == "octile":
        return max(dx, dy) + (math.sqrt(2) - 1) * min(dx, dy)
    if kind == "euclidean":
        return math.hypot(dx, dy)
    if kind == "zero":
        return 0.0
    raise ValueError("unknown heuristic: %r" % (kind,))


def astar(cells, start, goal, kind="octile", weight=1.0, diagonal=True):
    """A* search. Return (path, cost, expanded), or (None, math.inf, expanded).

    Order the priority queue by f = g + weight * heuristic(cell, goal, kind). Step costs
    come from neighbors() (no terrain costs here). `expanded` is the number of cells
    popped and expanded (count each cell once; count the goal too when it is popped).
    With weight 1 and an admissible heuristic the path must be optimal.

    Tip: push (f, -g, cell) to break ties towards cells closer to the goal.
    """
    if blocked(cells, start) or blocked(cells, goal):
        return None, math.inf, 0
    g, came_from = {start: 0.0}, {start: None}
    frontier, done = [(weight * heuristic(start, goal, kind), 0.0, start)], set()
    while frontier:
        _, neg_g, cell = heapq.heappop(frontier)
        if cell in done:
            continue
        done.add(cell)
        if cell == goal:
            return _walk_back(came_from, goal), g[goal], len(done)
        for nb, step in neighbors(cells, cell, diagonal):
            new = g[cell] + step
            if new < g.get(nb, math.inf):
                g[nb], came_from[nb] = new, cell
                heapq.heappush(frontier, (new + weight * heuristic(nb, goal, kind), -new, nb))
    return None, math.inf, len(done)


def inflate(cells, radius):
    """Grow the obstacles by `radius` cells (a float).

    Return a NEW grid of 0s and 1s, the same size, in which a cell is blocked if it was
    blocked, or if the distance between its centre and the centre of some blocked cell is
    <= radius. Cells outside the grid do not count as obstacles here. Do not change `cells`.

    inflate([[0, 0, 0], [0, 1, 0], [0, 0, 0]], 1.0) -> [[0, 1, 0], [1, 1, 1], [0, 1, 0]]
    """
    h, w = len(cells), len(cells[0])
    reach = int(math.floor(radius))
    out = [[1 if cells[r][c] else 0 for c in range(w)] for r in range(h)]
    for r in range(h):
        for c in range(w):
            if not cells[r][c]:
                continue
            for dr in range(-reach, reach + 1):
                for dc in range(-reach, reach + 1):
                    rr, cc = r + dr, c + dc
                    if 0 <= rr < h and 0 <= cc < w and dr * dr + dc * dc <= radius * radius + 1e-9:
                        out[rr][cc] = 1
    return out


# ---------------------------------------------------------------- lesson 3: smoothing, RRT, timing

def line_of_sight(cells, a, b):
    """True if the straight segment between the CENTRES of cells
    a and b crosses only free cells. Check points along the segment every 0.1 cells
    (including both ends): the point (x, y), in cell units measured from the grid's
    corner, lies in cell (floor(x), floor(y)), and the centre of cell (c, r) is
    (c + 0.5, r + 0.5).
    """
    (ax, ay), (bx, by) = (a[0] + 0.5, a[1] + 0.5), (b[0] + 0.5, b[1] + 0.5)
    n = max(1, int(math.ceil(math.hypot(bx - ax, by - ay) / 0.1)))
    for k in range(n + 1):
        x, y = ax + (bx - ax) * k / n, ay + (by - ay) * k / n
        if blocked(cells, (int(math.floor(x)), int(math.floor(y)))):
            return False
    return True


def shortcut_path(cells, path):
    """Remove zigzags from a path of cells.

    Start with the first cell. From the current cell, jump to the FURTHEST later cell of
    the path that is in line_of_sight; repeat from there until you reach the last cell.
    Return the list of kept cells. A path of 0, 1 or 2 cells is returned unchanged
    (as a new list).
    """
    if len(path) <= 2:
        return list(path)
    out, i = [path[0]], 0
    while i < len(path) - 1:
        j = len(path) - 1
        while j > i + 1 and not line_of_sight(cells, path[i], path[j]):
            j -= 1
        out.append(path[j])
        i = j
    return out


def rrt(segment_free, start, goal, bounds, rng=random, step=0.5, goal_bias=0.1, max_iter=5000):
    """A rapidly-exploring random tree in a continuous 2-D space.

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
    nodes, parent = [tuple(start)], [None]
    xmin, xmax, ymin, ymax = bounds
    for _ in range(max_iter):
        q = tuple(goal) if rng.random() < goal_bias else (rng.uniform(xmin, xmax), rng.uniform(ymin, ymax))
        i = min(range(len(nodes)), key=lambda k: (nodes[k][0] - q[0]) ** 2 + (nodes[k][1] - q[1]) ** 2)
        d = math.hypot(q[0] - nodes[i][0], q[1] - nodes[i][1])
        if d < 1e-12:
            continue
        s = min(step, d) / d
        new = (nodes[i][0] + s * (q[0] - nodes[i][0]), nodes[i][1] + s * (q[1] - nodes[i][1]))
        if not segment_free(nodes[i], new):
            continue
        nodes.append(new)
        parent.append(i)
        if math.hypot(goal[0] - new[0], goal[1] - new[1]) <= step and segment_free(new, goal):
            nodes.append(tuple(goal))
            parent.append(len(nodes) - 2)
            path, k = [], len(nodes) - 1
            while k is not None:
                path.append(nodes[k])
                k = parent[k]
            return path[::-1]
    return None


def trapezoid_profile(length, v_max, a_max, dt=0.1):
    """A rest-to-rest trapezoidal velocity profile over `length` metres.

    Return a list of (t, s, v) samples at t = 0, dt, 2 dt, ... and a final sample at the
    exact end time T, where s is the distance travelled and v the speed:
      * accelerate at a_max until v_max, cruise, then brake at a_max to stop at `length`;
      * if length < v_max^2 / a_max the profile is a triangle with peak sqrt(a_max * length).
    The first sample is (0, 0, 0) and the last is (T, length, 0). Every v is <= v_max.
    A length of 0 gives [(0.0, 0.0, 0.0)].

    trapezoid_profile(10, 1.0, 0.5)[-1] -> (12.0, 10.0, 0.0)
    """
    if length <= 0:
        return [(0.0, 0.0, 0.0)]
    if v_max * v_max / a_max >= length:
        vp = math.sqrt(a_max * length)
        ta, tc = vp / a_max, 0.0
    else:
        vp = v_max
        ta, tc = v_max / a_max, (length - v_max * v_max / a_max) / v_max
    T = 2 * ta + tc
    d_a = 0.5 * a_max * ta * ta

    def at(t):
        if t <= ta:
            return 0.5 * a_max * t * t, a_max * t
        if t <= ta + tc:
            return d_a + vp * (t - ta), vp
        tb = min(T - t, ta)
        return length - 0.5 * a_max * tb * tb, a_max * tb

    out, k = [], 0
    while k * dt < T - 1e-9:
        s, v = at(k * dt)
        out.append((k * dt, s, v))
        k += 1
    out.append((T, float(length), 0.0))
    return out


def warehouse_map(resolution=0.1):
    """A 12 m x 8 m warehouse at `resolution` metres per cell: outer walls, a loading dock
    on the left, five rows of shelving with gaps, a pillar and an office in one corner."""
    from robolib.world import GridMap
    W, H = int(round(12 / resolution)), int(round(8 / resolution))
    cells = [[0] * W for _ in range(H)]

    def box(x0, y0, x1, y1):
        for r in range(max(0, int(round(y0 / resolution))), min(H, int(round(y1 / resolution)))):
            for c in range(max(0, int(round(x0 / resolution))), min(W, int(round(x1 / resolution)))):
                cells[r][c] = 1
    t = resolution
    box(0, 0, 12, t)
    box(0, 8 - t, 12, 8)
    box(0, 0, t, 8)
    box(12 - t, 0, 12, 8)
    for i, x in enumerate((3.0, 4.6, 6.2, 7.8, 9.4)):          # shelving rows, 0.5 m deep
        gap = 3.4 if i % 2 == 0 else 4.4                      # a cross-aisle at different heights
        box(x, 1.2, x + 0.5, gap)
        box(x, gap + 1.0, x + 0.5, 6.8)
    box(1.4, 3.6, 1.8, 4.0)                                   # a pillar by the dock
    box(10.4, 6.0, 10.5, 8)                                   # office walls, top right
    box(10.4, 6.0, 11.0, 6.1)
    return GridMap(W, H, resolution, cells)
