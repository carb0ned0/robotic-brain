"""Project 8 demo: a warehouse robot plans and drives three missions with YOUR navigation stack.

Run it from the projects folder:
    python3 p08_navigation/demo.py              uses YOUR navigate.py
    python3 p08_navigation/demo.py --solution   uses the reference solution
Add --open to open the report in your browser automatically.

For each mission: inflate the map by the robot's radius (Task 6), plan with A* (Tasks 1, 4, 5),
shortcut the path (Task 7), give it a trapezoidal speed profile (Task 9) and drive it with
pure pursuit (Module 5). BFS, Dijkstra and weighted A* are compared (Tasks 2, 3, 5), and an
RRT plans the same mission in continuous space (Task 8).
"""
import math
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from robolib import use_project                                  # noqa: E402
from robolib.control import lookahead_point, pure_pursuit         # noqa: E402
from robolib.drive import step_pose                               # noqa: E402
from robolib.plan import warehouse_map                            # noqa: E402
from robolib.plot import Figure, save_html                        # noqa: E402
from robolib.world import distance_field, field_lookup            # noqa: E402

SOLUTION = use_project(__file__)
HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
RES, ROBOT_RADIUS, MARGIN = 0.1, 0.25, 0.1
V_MAX, A_MAX, LOOKAHEAD, DT = 0.8, 0.5, 0.3, 0.05
DOCK = (0.6, 2.0)
MISSIONS = [("dock to aisle 2", DOCK, (5.4, 6.2)), ("aisle 2 to aisle 5", (5.4, 6.2), (10.7, 1.6)),
            ("aisle 5 to the office", (10.7, 1.6), (11.0, 7.2))]
COLORS = ["#ff5a1f", "#1d5bbd", "#12804a"]


def cell(p):
    return int(p[0] / RES), int(p[1] / RES)


def centre(c):
    return ((c[0] + 0.5) * RES, (c[1] + 0.5) * RES)


def progress(path_m, x, y):
    """Arc length along path_m of the point on it nearest to (x, y)."""
    best, s0, best_s = float("inf"), 0.0, 0.0
    for (xa, ya), (xb, yb) in zip(path_m, path_m[1:]):
        dx, dy = xb - xa, yb - ya
        seg = math.hypot(dx, dy)
        u = 0.0 if seg == 0 else max(0.0, min(1.0, ((x - xa) * dx + (y - ya) * dy) / (seg * seg)))
        d = math.hypot(x - xa - u * dx, y - ya - u * dy)
        if d < best:
            best, best_s = d, s0 + u * seg
        s0 += seg
    return best_s


def speed_at(profile, s):
    """The profile's speed at distance s (linear interpolation between samples)."""
    for (t0, s_a, v_a), (t1, s_b, v_b) in zip(profile, profile[1:]):
        if s_a <= s <= s_b:
            return v_a if s_b == s_a else v_a + (v_b - v_a) * (s - s_a) / (s_b - s_a)
    return 0.0


def drive(path_m, profile, start_heading):
    """Follow path_m with pure pursuit. The speed comes from the profile at the robot's progress
    along the path, with a small floor so it can start and finish."""
    pose, idx, trail, t = (path_m[0][0], path_m[0][1], start_heading), 0, [], 0.0
    while t < 120:
        if math.hypot(path_m[-1][0] - pose[0], path_m[-1][1] - pose[1]) < 0.04:
            break
        v = max(0.08, speed_at(profile, progress(path_m, pose[0], pose[1])))
        target, idx = lookahead_point(path_m, pose[0], pose[1], LOOKAHEAD, idx)
        v, w = pure_pursuit(pose, target, v)
        w = max(-2.5, min(2.5, w))
        pose = step_pose(pose, v, w, DT)
        trail.append((t, pose[0], pose[1], v))
        t += DT
    return trail


def main():
    import navigate as N
    OUT.mkdir(exist_ok=True)
    m = warehouse_map(RES)
    radius_cells = (ROBOT_RADIUS + MARGIN) / RES
    safe = N.inflate(m.cells, radius_cells)                                          # Task 6
    field = distance_field(m, 1.0)

    fmap = Figure("Three missions in a 12 m x 8 m warehouse", "x (m)", "y (m)", equal=True, height=480,
                  xlim=(0, 12), ylim=(0, 8))
    halo = [[0.35 if safe[r][c] and not m.cells[r][c] else 0 for c in range(m.width)] for r in range(m.height)]
    fmap.grid(halo, cell=RES, low=0, high=1, color=(255, 90, 31))
    fmap.grid(m.cells, cell=RES, low=0, high=1, color=(23, 20, 15))
    fspeed = Figure("Speed while driving each mission (from its trapezoidal profile)", "time (s)", "speed (m/s)", height=300)
    rows = [["Mission", "A* path", "after shortcut", "cells expanded", "drive time", "closest to a wall"]]
    total_hits = 0
    for (name, a, b), col in zip(MISSIONS, COLORS):
        path, cost, expanded = N.astar(safe, cell(a), cell(b))                       # Tasks 1, 4, 5
        if path is None:
            raise RuntimeError("no path for mission %r" % name)
        short = N.shortcut_path(safe, path)                                          # Task 7
        pts = [a] + [centre(c) for c in short[1:-1]] + [b]
        length = sum(math.dist(p, q) for p, q in zip(pts, pts[1:]))
        prof = N.trapezoid_profile(length, V_MAX, A_MAX, DT)                         # Task 9
        trail = drive(pts, prof, math.atan2(pts[1][1] - pts[0][1], pts[1][0] - pts[0][0]))
        clearance = min(field_lookup(m, field, x, y) for _, x, y, _ in trail) - 0.5 * RES
        total_hits += sum(1 for _, x, y, _ in trail if m.occupied(x, y))
        fmap.path([centre(c) for c in path], color="#7d756c", width=1, dash="3 3",
                  label="A* path (grid steps)" if col == COLORS[0] else None)
        fmap.path([(x, y) for _, x, y, _ in trail], color=col, width=2.5, label="driven: " + name)
        fmap.scatter([p[0] for p in pts], [p[1] for p in pts], color=col, r=3.5)
        fspeed.line([s[0] for s in trail], [s[3] for s in trail], label=name, color=col)
        rows.append([name, "%.2f m" % (cost * RES), "%.2f m, %d waypoints" % (length, len(pts)), str(expanded),
                     "%.1f s" % trail[-1][0], "%.2f m" % clearance])

    # ---- the same mission with every planner
    a, b = cell(MISSIONS[0][1]), cell(MISSIONS[0][2])
    cmp_rows = [["Planner (mission 1)", "path length", "cells expanded", "time"]]
    t0 = time.perf_counter()
    p_bfs = N.bfs(safe, a, b)                                                        # Task 2
    t_bfs = time.perf_counter() - t0
    cmp_rows.append(["BFS (4-connected, fewest steps)", "%.2f m" % (N.path_cost(p_bfs) * RES), "-", "%.0f ms" % (1000 * t_bfs)])
    t0 = time.perf_counter()
    p_dij, c_dij = N.dijkstra(safe, a, b)                                            # Task 3
    t_dij = time.perf_counter() - t0
    cmp_rows.append(["Dijkstra", "%.2f m" % (c_dij * RES), "-", "%.0f ms" % (1000 * t_dij)])
    for label, kind, wgt in [("A* with h = 0", "zero", 1.0), ("A*, octile heuristic", "octile", 1.0),
                             ("weighted A*, w = 3", "octile", 3.0)]:
        t0 = time.perf_counter()
        p, c, e = N.astar(safe, a, b, kind, wgt)                                     # Task 5
        cmp_rows.append([label, "%.2f m" % (c * RES), str(e), "%.0f ms" % (1000 * (time.perf_counter() - t0))])

    def seg_free(p, q):
        n = max(1, int(math.dist(p, q) / (0.5 * RES)))
        return all(not N.blocked(safe, cell((p[0] + (q[0] - p[0]) * k / n, p[1] + (q[1] - p[1]) * k / n)))
                   for k in range(n + 1))
    frrt = Figure("RRT on the same mission (continuous space, same inflated map)", "x (m)", "y (m)", equal=True,
                  height=420, xlim=(0, 12), ylim=(0, 8))
    frrt.grid(halo, cell=RES, low=0, high=1, color=(255, 90, 31))
    frrt.grid(m.cells, cell=RES, low=0, high=1, color=(23, 20, 15))
    t0 = time.perf_counter()
    p_rrt = N.rrt(seg_free, MISSIONS[0][1], MISSIONS[0][2], (0, 12, 0, 8), random.Random(4), step=0.4)   # Task 8
    t_rrt = time.perf_counter() - t0
    if p_rrt:
        frrt.path(p_rrt, color="#a626a4", width=2, label="RRT path")
        cmp_rows.append(["RRT (step 0.4 m)", "%.2f m" % sum(math.dist(p, q) for p, q in zip(p_rrt, p_rrt[1:])), "-",
                         "%.0f ms" % (1000 * t_rrt)])
    frrt.path([centre(c) for c in p_dij], color="#17140f", width=1.5, dash="4 3", label="Dijkstra path")

    path = save_html(OUT / "navigation_report.html", [fmap, fspeed, frrt],
                     title="A warehouse navigation stack",
                     notes=["Computed with navigate.py (%s)." % ("the reference solution" if SOLUTION else "your code"),
                            "The robot has a %.2f m radius. Every wall is grown by that radius plus a %.2f m margin "
                            "(the orange halo), so the planner can treat the robot as a point. A* plans on that "
                            "inflated grid; shortcutting turns hundreds of grid steps into a few straight legs; each "
                            "mission gets a trapezoidal speed profile (at most %.1f m/s and %.1f m/s squared); pure "
                            "pursuit with a %.2f m lookahead drives it." % (ROBOT_RADIUS, MARGIN, V_MAX, A_MAX, LOOKAHEAD),
                            "\"Closest to a wall\" is the smallest distance from the robot's centre to a wall cell "
                            "while driving: it must stay above the radius, %.2f m. Points of the driven path "
                            "inside a wall: %d." % (ROBOT_RADIUS, total_hits)],
                     table=rows + [["", "", "", "", "", ""]] + cmp_rows, open_browser="--open" in sys.argv)
    print("Three missions driven, closest approach %s. Report written to: %s" % (min(r[5] for r in rows[1:]), path))


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as e:
        print("Not yet! The demo needs every task finished. The first unfinished one it reached: %s" % e)
        print("Run 'python3 check.py p08' to see progress, or add --solution to see the finished report.")
        sys.exit(1)
