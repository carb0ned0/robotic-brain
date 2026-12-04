"""Project 4 demo: a two-link arm draws a square, a circle and a star.

Run it from the projects folder:
    python3 p04_arm/demo.py              uses YOUR arm.py
    python3 p04_arm/demo.py --solution   uses the reference solution
Add --open to open the report in your browser automatically.

Each shape is a list of waypoints. Your trace() turns it into joint angles with
your ik_numeric(); the report then runs your forward() on those angles to see
what the pen really drew, and compares numerical IK with the exact formula.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from robolib import use_project                 # noqa: E402
from robolib.plot import Figure, save_html       # noqa: E402

SOLUTION = use_project(__file__)
HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
LENGTHS = [0.5, 0.35]


def shapes():
    square = [(0.35, 0.15), (0.6, 0.15), (0.6, 0.4), (0.35, 0.4), (0.35, 0.15)]
    circle = [(-0.15 + 0.15 * math.cos(2 * math.pi * k / 48), 0.55 + 0.15 * math.sin(2 * math.pi * k / 48))
              for k in range(49)]
    star = []
    for k in range(6):
        a = math.pi / 2 + k * 4 * math.pi / 5            # every second point of a pentagon
        star.append((-0.45 + 0.17 * math.cos(a), 0.05 + 0.17 * math.sin(a)))
    return [("square", square, "#ff5a1f"), ("circle", circle, "#1d5bbd"), ("star", star, "#12804a")]


def main():
    import arm as A
    OUT.mkdir(exist_ok=True)
    r_min, r_max = A.workspace_radii(LENGTHS)                                  # Task 1
    f1 = Figure("The arm's workspace and the three drawings", "x (m)", "y (m)",
                equal=True, height=560, xlim=(-0.9, 0.9), ylim=(-0.45, 0.9))
    f1.circle(0, 0, r_max, stroke="#d9d1c6", width=1.5)
    f1.circle(0, 0, r_min, stroke="#d9d1c6", width=1.5)
    f2 = Figure("Joint angles while drawing", "point along the drawings", "angle (degrees)")
    rows = [["Shape", "Waypoints reachable", "Points solved", "Worst pen error", "Largest joint jump"]]
    q = [0.4, 1.4]
    t1s, t2s, idx = [], [], 0
    for name, pts, color in shapes():
        ok = all(A.is_reachable(x, y, LENGTHS) for x, y in pts)               # Task 1
        configs = A.trace(pts, q, LENGTHS, step=0.01)                           # Tasks 6 and 7
        drawn = [A.forward(c, LENGTHS)[:2] for c in configs]                   # Task 2
        f1.path(pts, color="#d9d1c6", width=7)
        f1.path(drawn, label="drawn: " + name, color=color, width=2.2)
        for c in configs[:: max(1, len(configs) // 4)]:
            f1.path(A.joint_positions(c, LENGTHS), color="rgba(23,20,15,0.35)", width=3)  # Task 3
        # worst distance from each drawn point to the nearest point of the intended shape
        worst = 0.0
        for d in drawn:
            best = 9.0
            for (xa, ya), (xb, yb) in zip(pts, pts[1:]):
                L2 = (xb - xa) ** 2 + (yb - ya) ** 2 or 1e-12
                s = max(0.0, min(1.0, ((d[0] - xa) * (xb - xa) + (d[1] - ya) * (yb - ya)) / L2))
                best = min(best, math.hypot(d[0] - xa - s * (xb - xa), d[1] - ya - s * (yb - ya)))
            worst = max(worst, best)
        jump = max(max(abs(a - b) for a, b in zip(c1, c2)) for c1, c2 in zip(configs, configs[1:]))
        rows.append([name, "yes" if ok else "NO", str(len(configs)), "%.4f mm" % (worst * 1000),
                     "%.1f degrees" % math.degrees(jump)])
        for c in configs:
            t1s.append(math.degrees(c[0]))
            t2s.append(math.degrees(c[1]))
        q = configs[-1]
        idx += len(configs)
    f1.robot(0, 0, math.pi / 2, size=0.08, color="#17140f", label="base")
    xs = list(range(len(t1s)))
    f2.line(xs, t1s, label="shoulder theta1", color="#ff5a1f")
    f2.line(xs, t2s, label="elbow theta2", color="#1d5bbd")

    # Numerical against exact IK, and the singularity, measured with Task 4's Jacobian.
    comp = []
    for target in [(0.62, 0.18), (-0.3, 0.5), (0.1, -0.6)]:
        exact = A.ik_analytic(target[0], target[1], LENGTHS[0], LENGTHS[1])     # Task 5
        num, okn = A.ik_numeric(target, [0.0, 0.5], LENGTHS)                     # Task 6
        comp.append(max(abs(a - b) for a, b in zip(exact, num)) if okn else float("inf"))
    dets, angles = [], []
    for k in range(0, 181, 3):
        J = A.jacobian([0.3, math.radians(k)], LENGTHS)                         # Task 4
        dets.append(J[0][0] * J[1][1] - J[0][1] * J[1][0])
        angles.append(k)
    f3 = Figure("det J: the arm loses a direction of motion when straight (0) or folded (180)",
                "elbow angle theta2 (degrees)", "det J")
    f3.line(angles, dets, color="#a626a4")
    f3.hline(0.0)
    rows.append(["numerical vs exact IK", "", "3 targets", "", "%.1e rad apart" % max(comp)])
    path = save_html(OUT / "arm_report.html", [f1, f2, f3], title="A two-link arm that draws",
                     notes=["Computed with arm.py (%s)." % ("the reference solution" if SOLUTION else "your code"),
                            "The thick pale lines are the intended shapes; the thin coloured lines are what the "
                            "pen really drew, found by running forward kinematics on the angles from trace(). "
                            "The grey arms are snapshots. Each IK solve starts from the last answer, so the joints "
                            "move smoothly and the arm never flips between elbow up and elbow down."],
                     table=rows, open_browser="--open" in sys.argv)
    print("Drew %d points. Workspace %.2f to %.2f m. Report written to: %s" % (len(t1s), r_min, r_max, path))


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as e:
        print("Not yet! The demo needs every task finished. The first unfinished one it reached: %s" % e)
        print("Run 'python3 check.py p04' to see progress, or add --solution to see the finished report.")
        sys.exit(1)
