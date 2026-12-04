"""Project 7 demo: a robot finds itself, maps a floor, and fixes its drift with a loop closure.

Run it from the projects folder:
    python3 p07_localization/demo.py              uses YOUR localize.py
    python3 p07_localization/demo.py --solution   uses the reference solution
Add --open to open the report in your browser automatically. It takes about 20 seconds.

1. Global localization: 1,000 particles spread over a 10 m x 5 m floor plan find the
   robot from its 12-beam lidar and noisy odometry (Tasks 1 to 4).
2. Mapping with known poses: the same drive builds an occupancy grid (Tasks 5 and 6).
3. SLAM in miniature: with drifting odometry the map smears; loop closures and
   pose-graph optimisation pull the trajectory, and the map, back into shape (Task 7).
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from robolib import use_project                         # noqa: E402
from robolib.plot import Figure, save_html               # noqa: E402
from robolib.world import demo_map, lidar_scan           # noqa: E402

SOLUTION = use_project(__file__)
HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
MAX_RANGE, BEAMS = 6.0, 12
START = (1.0, 1.5, 0.0)
ROUTE = [(4.25, 1.5), (4.25, 2.5), (7.0, 2.5), (7.0, 4.5), (3.25, 4.5), (3.25, 2.5), (4.25, 2.5),
         (4.25, 1.5), (1.0, 1.5)]


def drive(rng, wrap):
    """Yield (true pose, odometry d, odometry dtheta) for one lap of ROUTE. The real motion
    differs a little from what the odometry reports."""
    pose, wp = list(START), 0
    while wp < len(ROUTE):
        tx, ty = ROUTE[wp]
        dx, dy = tx - pose[0], ty - pose[1]
        dist = math.hypot(dx, dy)
        if dist < 0.15:
            wp += 1
            continue
        err = wrap(math.atan2(dy, dx) - pose[2])
        dth = max(-0.5, min(0.5, err))
        d = 0.0 if abs(err) > 0.5 else min(0.2, dist)
        pose[2] = wrap(pose[2] + dth + rng.gauss(0, 0.01))
        real = d * (1 + rng.gauss(0, 0.03))
        pose[0] += real * math.cos(pose[2])
        pose[1] += real * math.sin(pose[2])
        yield tuple(pose), d, dth


def map_figure(title, m, height=330):
    f = Figure(title, "x (m)", "y (m)", equal=True, height=height, xlim=(0, 10), ylim=(0, 5))
    f.grid(m.cells, cell=m.res, low=0, high=1, color=(23, 20, 15))
    return f


def localize(L, m):
    rng = random.Random(3)
    pf = L.ParticleFilter(m, 1000, rng, sigma=0.5, max_range=MAX_RANGE)                    # Task 4
    snaps, errs, spreads, poses, scans = [], [], [], [], []
    snap_at = {0, 3, 12}
    map_rng = random.Random(21)
    snaps.append((-1, list(pf.particles), START, lidar_scan(m, START, BEAMS, MAX_RANGE)))
    for step, (pose, d, dth) in enumerate(drive(rng, L.wrap_angle)):
        pf.predict(d, dth, 0.03, 0.03)                                                       # Tasks 1 and 4
        scan = lidar_scan(m, pose, BEAMS, MAX_RANGE, noise=0.03, rng=rng)
        pf.update(scan)                                                                      # Tasks 2 and 4
        pf.resample()                                                                        # Tasks 3 and 4
        x, y, th, spread = pf.estimate()
        errs.append(math.hypot(x - pose[0], y - pose[1]))
        spreads.append(spread)
        poses.append(pose)
        scans.append(lidar_scan(m, pose, 60, MAX_RANGE, noise=0.03, rng=map_rng))    # a denser scan for mapping
        if step in snap_at:
            snaps.append((step, list(pf.particles), pose, scan))
    figs = []
    for step, parts, pose, scan in snaps:
        title = ("Before any measurement: 1,000 particles over the whole floor" if step < 0 else
                 "Particles after %d step%s" % (step + 1, "" if step == 0 else "s"))
        f = map_figure(title, m, height=300)
        f.scatter([p[0] for p in parts], [p[1] for p in parts], color="#1d5bbd", r=1.6,
                  label="particles" if step < 0 else None)
        for a, r in scan:
            f.line([pose[0], pose[0] + r * math.cos(pose[2] + a)], [pose[1], pose[1] + r * math.sin(pose[2] + a)],
                   color="rgba(255,90,31,0.45)", width=1)
        f.robot(pose[0], pose[1], pose[2], size=0.35, label="the robot" if step < 0 else None)
        figs.append(f)
    fe = Figure("Localization error and particle-cloud spread", "step", "metres", height=300)
    fe.line(list(range(1, len(errs) + 1)), errs, label="error of the estimate", color="#ff5a1f")
    fe.line(list(range(1, len(spreads) + 1)), spreads, label="spread of the cloud", color="#1d5bbd", dash="5 4")
    conv = next((k for k in range(len(errs)) if all(e < 0.3 for e in errs[k:])), None)
    return figs + [fe], conv, errs, poses, scans


def build_map(L, m, poses, scans):
    g = L.OccupancyGrid(m.width, m.height, m.res)                                           # Task 6
    for pose, scan in zip(poses, scans):
        g.update_scan(pose, scan, MAX_RANGE)                                                 # Tasks 5 and 6
    return g


def score(g, m):
    right = wrong = 0
    for r in range(m.height):
        for c in range(m.width):
            p = g.probability(c, r)
            if 0.35 <= p <= 0.65:
                continue
            right += (p > 0.65) == bool(m.cells[r][c])
            wrong += (p > 0.65) != bool(m.cells[r][c])
    return right, wrong


def grid_figure(title, g, path=None, path_label=None, color="#ff5a1f"):
    f = Figure(title, "x (m)", "y (m)", equal=True, height=330, xlim=(0, 10), ylim=(0, 5))
    cells = [[g.probability(c, r) for c in range(g.width)] for r in range(g.height)]
    f.grid(cells, cell=g.res, low=0.0, high=1.0, color=(23, 20, 15))
    if path:
        f.path(path, label=path_label, color=color, width=1.8)
    return f


def slam(L, m, poses, scans):
    """Odometry with a slow sideways drift, then a pose graph with loop closures."""
    rng = random.Random(11)
    bias = (0.012, -0.018)                                       # metres of drift per step, in the world frame
    odo = [poses[0][:2]]
    for k in range(1, len(poses)):
        dx = poses[k][0] - poses[k - 1][0] + bias[0] + rng.gauss(0, 0.005)
        dy = poses[k][1] - poses[k - 1][1] + bias[1] + rng.gauss(0, 0.005)
        odo.append((odo[-1][0] + dx, odo[-1][1] + dy))
    keys = list(range(0, len(poses), 4))                         # keyframes: one graph node every 4 steps
    if keys[-1] != len(poses) - 1:
        keys.append(len(poses) - 1)
    nodes = [odo[k] for k in keys]
    edges = [(n - 1, n, nodes[n][0] - nodes[n - 1][0], nodes[n][1] - nodes[n - 1][1], 1.0) for n in range(1, len(keys))]
    closures = []
    for b in range(len(keys)):
        for a in range(b - 5):                                   # "I have been here before" (simulated place recognition)
            pa, pb = poses[keys[a]], poses[keys[b]]
            if math.hypot(pb[0] - pa[0], pb[1] - pa[1]) < 0.3:
                closures.append((a, b, pb[0] - pa[0] + rng.gauss(0, 0.01), pb[1] - pa[1] + rng.gauss(0, 0.01), 20.0))
                break
    opt = L.optimize_pose_graph(nodes, edges + closures, sweeps=2000)                                     # Task 7
    fixed = []                                                   # move every pose by its keyframes' correction
    for k in range(len(poses)):
        n = max(i for i, kk in enumerate(keys) if kk <= k)
        n2 = min(n + 1, len(keys) - 1)
        s = 0.0 if n2 == n else (k - keys[n]) / (keys[n2] - keys[n])
        cx = (1 - s) * (opt[n][0] - nodes[n][0]) + s * (opt[n2][0] - nodes[n2][0])
        cy = (1 - s) * (opt[n][1] - nodes[n][1]) + s * (opt[n2][1] - nodes[n2][1])
        fixed.append((odo[k][0] + cx, odo[k][1] + cy))

    def err(ps):
        return sum(math.hypot(p[0] - q[0], p[1] - q[1]) for p, q in zip(ps, poses)) / len(ps)
    g_odo = build_map(L, m, [(p[0], p[1], q[2]) for p, q in zip(odo, poses)], scans)
    g_fix = build_map(L, m, [(p[0], p[1], q[2]) for p, q in zip(fixed, poses)], scans)
    f1 = grid_figure("Map built from drifting odometry (%.2f m mean pose error)" % err(odo), g_odo,
                     odo, "odometry path", "#a626a4")
    f2 = grid_figure("Map rebuilt after pose-graph optimisation (%.2f m)" % err(fixed), g_fix,
                     list(fixed), "optimised path")
    for a, b, *_ in closures:
        f2.line([opt[a][0], opt[b][0]], [opt[a][1], opt[b][1]], color="#12804a", width=3)
    f2.scatter([p[0] for p in opt], [p[1] for p in opt], color="#ff5a1f", r=2.5, label="keyframes (graph nodes)")
    return [f1, f2], err(odo), err(fixed), len(closures), score(g_odo, m), score(g_fix, m)


def main():
    import localize as L
    OUT.mkdir(exist_ok=True)
    m = demo_map()
    figs, conv, errs, poses, scans = localize(L, m)
    g = build_map(L, m, poses, scans)
    right, wrong = score(g, m)
    known = sum(1 for r in range(m.height) for c in range(m.width) if not 0.35 <= g.probability(c, r) <= 0.65)
    fmap = grid_figure("Occupancy grid from one lap with known poses", g, [p[:2] for p in poses], "path")
    slam_figs, e_odo, e_fix, n_close, s_odo, s_fix = slam(L, m, poses, scans)
    rows = [["Measure", "Value"],
            ["steps driven", str(len(poses))],
            ["localization: within 0.3 m from step", str(conv + 1) if conv is not None else "never"],
            ["localization: final error", "%.2f m" % errs[-1]],
            ["map with known poses: cells decided / correct", "%d / %d" % (known, right)],
            ["map with known poses: cells that disagree with the true map (mostly wall edges seen at grazing angles)", str(wrong)],
            ["drifting odometry: mean pose error / wrong map cells", "%.2f m / %d" % (e_odo, s_odo[1])],
            ["after %d loop closures: mean pose error / wrong map cells" % n_close, "%.2f m / %d" % (e_fix, s_fix[1])]]
    path = save_html(OUT / "localization_report.html", figs + [fmap] + slam_figs,
                     title="Localization and mapping with a lidar",
                     notes=["Computed with localize.py (%s)." % ("the reference solution" if SOLUTION else "your code"),
                            "The first charts show global localization: 1,000 particles start spread over the whole floor. "
                            "Each step the robot turns and drives (with a little error), takes a 12-beam scan, and the "
                            "filter predicts, weights and resamples. The cloud collapses onto a few look-alike places "
                            "and then onto one.",
                            "The maps are built from a denser 60-beam scan taken at the same poses. Grey shading is the map. In the occupancy grids, dark is probably occupied, light is "
                            "probably free, and mid-grey is unknown.",
                            "The SLAM part replays the same scans with odometry that drifts a centimetre or two per step. "
                            "Pasting scans at drifting poses smears every wall. Every fourth pose is a keyframe, a node of "
                            "the graph. Whenever the robot returns within 30 cm of an earlier keyframe, a stiff loop-closure edge (green) is added, and Gauss-Seidel relaxation "
                            "spreads the correction back along the path. It needs about 2,000 sweeps here: each sweep moves information only one "
                            "node along the chain, which is why real SLAM back-ends solve the whole system at once with "
                            "sparse linear algebra (g2o, GTSAM, Ceres) instead."],
                     table=rows, open_browser="--open" in sys.argv)
    print("Localized from step %s; loop closures cut pose error from %.2f m to %.2f m. Report written to: %s"
          % (conv + 1 if conv is not None else "never", e_odo, e_fix, path))


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as e:
        print("Not yet! The demo needs every task finished. The first unfinished one it reached: %s" % e)
        print("Run 'python3 check.py p07' to see progress, or add --solution to see the finished report.")
        sys.exit(1)
