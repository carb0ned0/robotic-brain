"""Project 2 demo: put your maths library to work.

Run it from the projects folder:
    python3 p02_robomath/demo.py              uses YOUR robomath.py
    python3 p02_robomath/demo.py --solution   uses the reference solution
Add --open to open the report in your browser automatically.

The report shows a lidar scan placed on a map with your transforms, gradient
descent paths on a contour map, sensor noise with your Gaussian, and a Bayes
update in a corridor.
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from robolib import use_project            # noqa: E402
from robolib.plot import Figure, save_html  # noqa: E402

SOLUTION = use_project(__file__)
HERE = Path(__file__).resolve().parent
OUT = HERE / "out"

# The room: outer walls, a box and a short wall. Coordinates in metres.
WALLS = [((0, 0), (8, 0)), ((8, 0), (8, 5)), ((8, 5), (0, 5)), ((0, 5), (0, 0)),
         ((5, 1), (6, 1)), ((6, 1), (6, 2)), ((6, 2), (5, 2)), ((5, 2), (5, 1)),
         ((1.5, 3.6), (3.8, 3.6))]


def ray_hit(origin, angle, max_range=12.0):
    """How far a ray travels before it meets a wall. This plays the real world, so
    it does not use your code: it solves origin + t * direction = wall point."""
    ox, oy = origin
    dx, dy = math.cos(angle), math.sin(angle)
    best = max_range
    for (x1, y1), (x2, y2) in WALLS:
        ex, ey = x2 - x1, y2 - y1
        den = dx * ey - dy * ex
        if abs(den) < 1e-12:
            continue                                     # parallel: never meets
        t = ((x1 - ox) * ey - (y1 - oy) * ex) / den      # distance along the ray
        u = ((x1 - ox) * dy - (y1 - oy) * dx) / den      # position along the wall, 0 to 1
        if t > 1e-9 and 0.0 <= u <= 1.0:
            best = min(best, t)
    return best


def bowl(p):
    return p[0] ** 2 + 3 * p[1] ** 2


def main():
    import robomath as M
    rng = random.Random(7)
    OUT.mkdir(exist_ok=True)

    # ---- 1. A lidar scan placed on the map with your transforms
    x, y, th = 2.4, 1.5, math.radians(35)                # the robot's pose on the map
    mount = 0.2                                          # the lidar sits 20 cm ahead of the centre
    T_world_robot = M.make_transform(x, y, th)
    T_robot_lidar = M.make_transform(mount, 0.0, 0.0)
    T_world_lidar = M.mat_mul(T_world_robot, T_robot_lidar)
    T_lidar_world = M.invert_transform(T_world_lidar)
    lx, ly = x + mount * math.cos(th), y + mount * math.sin(th)   # the true lidar position
    placed, truth, round_trip = [], [], 0.0
    for deg in range(-135, 136, 3):
        bearing = math.radians(deg)
        true_range = ray_hit((lx, ly), th + bearing)
        reading = true_range + rng.gauss(0, 0.01)                 # 1 cm of range noise
        in_lidar = M.polar_to_xy(reading, bearing)                # Task 5
        on_map = M.apply_transform(T_world_lidar, in_lidar)       # Tasks 6 and 7
        placed.append(on_map)
        truth.append((lx + true_range * math.cos(th + bearing), ly + true_range * math.sin(th + bearing)))
        back = M.apply_transform(T_lidar_world, on_map)
        round_trip = max(round_trip, M.distance(back, in_lidar))
    errors = [M.distance(p, q) for p, q in zip(placed, truth)]
    mean_error = M.mean(errors)

    f1 = Figure("A lidar scan placed on the map with your transforms", "x (m)", "y (m)", equal=True, height=500,
                xlim=(-0.4, 8.4), ylim=(-0.3, 7.0))
    for i, ((x1, y1), (x2, y2)) in enumerate(WALLS):
        f1.line([x1, x2], [y1, y2], label="walls" if i == 0 else None, color="#17140f", width=3)
    for i in range(0, len(placed), 5):
        f1.line([lx, placed[i][0]], [ly, placed[i][1]], label="some of the laser beams" if i == 0 else None,
                color="#d9d1c6", width=1)
    f1.scatter([p[0] for p in placed], [p[1] for p in placed], label="readings placed by your code", color="#ff5a1f", r=3.2)
    f1.robot(x, y, th, size=0.35, color="#1d5bbd", label="robot")

    # ---- 2. Gradient descent on the lesson's bowl
    f2 = Figure("Gradient descent on f(x, y) = x² + 3y²", "x", "y", equal=True, height=440)
    for c in (0.5, 2, 5, 10, 18, 28):
        ring = [(math.sqrt(c) * math.cos(2 * math.pi * i / 120), math.sqrt(c / 3) * math.sin(2 * math.pi * i / 120))
                for i in range(121)]
        f2.path(ring, color="#ddd5ca", width=1)
    f3 = Figure("The loss at every step (log scale)", "step", "log10 of f(p)")
    finals = []
    for lr, col in ((0.05, "#1d5bbd"), (0.15, "#12804a"), (0.32, "#ff5a1f")):
        path = M.gradient_descent(bowl, (4.0, 2.0), lr, 25)      # Tasks 8 and 9
        f2.path(path, label="learning rate %.2f" % lr, color=col)
        f2.scatter([p[0] for p in path], [p[1] for p in path], color=col, r=2.6)
        f3.line(range(len(path)), [math.log10(max(bowl(p), 1e-12)) for p in path], label="learning rate %.2f" % lr, color=col)
        finals.append((lr, bowl(path[-1])))

    # ---- 3. Sensor noise and your Gaussian
    readings = [2.0 + rng.gauss(0, 0.05) for _ in range(2000)]
    mu = M.mean(readings)
    sigma = math.sqrt(M.variance(readings))
    width = 0.01
    centres = [1.805 + i * width for i in range(40)]
    counts = [0] * 40
    for r in readings:
        i = int((r - 1.80) / width)
        if 0 <= i < 40:
            counts[i] += 1
    density = [c / (len(readings) * width) for c in counts]
    f4 = Figure("2,000 range readings of a wall 2 m away, with your Gaussian", "reading (m)", "density", ylim=(0, 11.5))
    f4.bars(centres, density, width=width * 0.92, label="histogram of the readings", color="#8a9bb8")
    xs = [1.8 + i * 0.002 for i in range(201)]
    f4.line(xs, [M.gaussian_pdf(v, mu, sigma) for v in xs], label="gaussian_pdf with your mean and spread", color="#ff5a1f", width=2.5)
    f4.vline(mu, label="mean %.4f m" % mu)

    # ---- 4. Bayes: which corridor cell is the robot in?
    doors = {1, 4, 7}
    prior = [0.1] * 10
    saw_door = [0.9 if i in doors else 0.2 for i in range(10)]
    posterior = M.bayes_update(prior, saw_door)                # Task 11
    f5 = Figure("Where is the robot? Doors at cells 1, 4 and 7; the detector says 'door'", "corridor cell", "probability",
                ylim=(0, 0.34))
    f5.bars([i - 0.2 for i in range(10)], prior, width=0.38, label="before: no idea (prior)", color="#b9b0a4")
    f5.bars([i + 0.2 for i in range(10)], posterior, width=0.38, label="after the reading (posterior)", color="#ff5a1f")

    table = [["Measure", "Value"],
             ["lidar readings placed", len(placed)],
             ["mean distance from the true wall points", "%.1f mm (the noise alone gives about 8 mm)" % (1000 * mean_error)],
             ["worst round trip through invert_transform", "%.2g m" % round_trip]]
    table += [["f after 25 steps, learning rate %.2f" % lr, "%.3g" % fv] for lr, fv in finals]
    table += [["noise: your mean and standard deviation", "%.4f m and %.4f m (true: 2.0000 and 0.0500)" % (mu, sigma)],
              ["belief in each door cell after one reading", "%.3f (was 0.100)" % posterior[1]]]
    path = save_html(OUT / "robomath_report.html", [f1, f2, f3, f4, f5], title="robomath at work",
                     notes=["Every number and chart here was computed with robomath.py (%s)." %
                            ("the reference solution" if SOLUTION else "your code"),
                            "The orange lidar points should sit on the black walls. If they float in the wrong place, "
                            "check polar_to_xy (Task 5) and the transforms (Tasks 6 and 7)."],
                     table=table, open_browser="--open" in sys.argv)
    print("Placed %d lidar readings; mean distance from the true walls %.1f mm." % (len(placed), 1000 * mean_error))
    if mean_error > 0.05:
        print("Hmm: the readings do not line up with the walls. Check Tasks 5, 6 and 7.")
    print("Noise estimate: mean %.4f m, standard deviation %.4f m." % (mu, sigma))
    print("Report written to:", path)


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as e:
        print("Not yet! The demo needs every task finished. The first unfinished one it reached: %s" % e)
        print("Run 'python3 check.py p02' to see progress, or add --solution to see the finished report.")
        sys.exit(1)
