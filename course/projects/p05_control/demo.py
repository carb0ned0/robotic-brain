"""Project 5 demo: tune a PID on a simulated motor, then follow a winding track with pure pursuit.

Run it from the projects folder:
    python3 p05_control/demo.py              uses YOUR controller.py
    python3 p05_control/demo.py --solution   uses the reference solution
Add --open to open the report in your browser automatically.

Part 1. A DC motor (robolib.control.DCMotor, limited to +-12 V) must turn its
shaft to 1 radian, then to 4 radians, and then hold against a load. Your twiddle
tunes the gains; P, textbook PID and RobustPID are compared with step_metrics.
Part 2. A simulated diff-drive robot (robolib.drive.DiffDriveSim, with slip and a
slightly larger right wheel) drives a 23 m winding track using your
lookahead_point and pure_pursuit, for three lookahead distances.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from robolib import use_project                        # noqa: E402
from robolib.plot import Figure, save_html              # noqa: E402
from robolib.control import DCMotor, winding_track      # noqa: E402
from robolib.drive import DiffDriveSim, wheel_speeds    # noqa: E402

SOLUTION = use_project(__file__)
HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
DT = 0.005


def setpoint(t):
    return 0.0 if t < 0.1 else (1.0 if t < 2.0 else 4.0)


def run_motor(controller, seconds=6.0, noise=0.002):
    motor = DCMotor(noise=noise, seed=2)
    ts, ys, vs = [], [], []
    y = motor.measure()
    for k in range(int(round(seconds / DT))):
        t = k * DT
        motor.load = 0.3 if t >= 4.0 else 0.0           # picks up a load at 4 s
        u = controller.update(setpoint(t), y)
        y = motor.step(u, DT)
        ts.append(t + DT)
        ys.append(motor.angle)
        vs.append(motor.applied)
    return ts, ys, vs


def main():
    import controller as C
    OUT.mkdir(exist_ok=True)

    # ---- Part 1: tune on a 1 rad step against a load (2 s), with a cost that punishes overshoot
    def cost(g):
        pid = C.RobustPID(g[0], g[1], g[2], DT, -12.0, 12.0, d_alpha=0.6)
        motor = DCMotor(load=0.3)
        total, peak = 0.0, 0.0
        for k in range(400):
            y = motor.step(pid.update(1.0, motor.angle), DT)
            total += abs(1.0 - y) * DT
            peak = max(peak, y)
        return total + 0.5 * max(0.0, peak - 1.0)

    gains, best = C.twiddle(cost, [5.0, 0.0, 0.0], [5.0, 5.0, 0.2], max_rounds=25)    # Task 5
    kp, ki, kd = gains
    print("twiddle tuned Kp = %.2f, Ki = %.2f, Kd = %.3f (cost %.4f)" % (kp, ki, kd, best))
    runs = [("P only (Kp = %.1f)" % kp, C.PController(kp), "#7d756c"),                  # Task 1
            ("textbook PID", C.PID(kp, ki, kd, DT), "#1d5bbd"),                         # Task 3
            ("RobustPID", C.RobustPID(kp, ki, kd, DT, -12.0, 12.0, d_alpha=0.6), "#ff5a1f")]  # Task 4
    f1 = Figure("Motor angle: 1 rad at 0.1 s, 4 rad at 2 s, a load from 4 s", "time (s)", "angle (rad)", height=440)
    f2 = Figure("Voltage actually applied (the driver clips at 12 V)", "time (s)", "volts", height=300)
    f1.line([0, 0.1, 0.1, 2.0, 2.0, 6.0], [0, 0, 1, 1, 4, 4], label="setpoint", color="#12804a", dash="5 4")
    rows = [["Controller", "Step 1 overshoot", "Step 1 settling", "Step 2 overshoot", "Step 2 settling", "Error after 6 s"]]
    for name, ctl, color in runs:
        ts, ys, vs = run_motor(ctl)
        f1.line(ts[::4], ys[::4], label=name, color=color)
        f2.line(ts[::4], vs[::4], label=name, color=color)
        i1, i2 = int(0.1 / DT), int(2.0 / DT)
        m1 = C.step_metrics(ts[i1:i2], ys[i1:i2], 1.0)                                  # Task 2
        m2 = C.step_metrics(ts[i2:int(4.0 / DT)], ys[i2:int(4.0 / DT)], 4.0, start=1.0)
        fmt = lambda m, base: "never" if m["settling_time"] is None else "%.2f s" % (m["settling_time"] - base)
        rows.append([name, "%.1f%%" % m1["overshoot"], fmt(m1, 0.1), "%.1f%%" % m2["overshoot"], fmt(m2, 2.0),
                     "%.4f rad" % (4.0 - ys[-1])])

    # ---- Part 2: pure pursuit on a winding track
    track = winding_track()
    f3 = Figure("Pure pursuit round a 23 m winding track", "x (m)", "y (m)", equal=True, height=560)
    f3.path(track, label="track", color="#d9d1c6", width=8)
    f4 = Figure("Cross-track error along the track", "distance along the track (m)", "|cross-track error| (m)")
    colors = {0.3: "#1d5bbd", 0.8: "#ff5a1f", 1.6: "#a626a4"}
    for L in (0.3, 0.8, 1.6):
        sim = DiffDriveSim(pose=(0.0, -0.3, 0.2), slip=0.02, right_scale=1.01, max_wheel_speed=1.0, seed=4)
        idx, xs, errs, dists, done, t = 0, [], [], [], False, 0.0
        while t < 90 and not done:
            x, y, th = sim.pose
            cte, idx = C.cross_track_error(track, x, y)                                 # Task 6
            goal, _ = C.lookahead_point(track, x, y, L, start=idx)                      # Task 7
            v, w = C.pure_pursuit(sim.pose, goal, 0.5)                                  # Task 8
            if math.hypot(track[-1][0] - x, track[-1][1] - y) < L:                      # slow down at the end
                v, w = C.pure_pursuit(sim.pose, track[-1], 0.5 * math.hypot(track[-1][0] - x, track[-1][1] - y) / L)
                done = math.hypot(track[-1][0] - x, track[-1][1] - y) < 0.05
            vl, vr = wheel_speeds(v, w, 0.3)
            sim.step(vl, vr, 0.05)
            t += 0.05
            xs.append((x, y))
            if t > 3.0:                                                                 # after the start-up
                errs.append(abs(cte))
                dists.append(0.05 * (idx + 0.5))
        f3.path(xs[::2], label="lookahead %.1f m" % L, color=colors[L], width=2)
        f4.line(dists[::2], errs[::2], label="lookahead %.1f m" % L, color=colors[L])
        rows.append(["pure pursuit, lookahead %.1f m" % L, "mean |CTE|", "%.1f cm" % (100 * sum(errs) / len(errs)),
                     "worst |CTE|", "%.1f cm" % (100 * max(errs)), "%.1f s" % t])

    path = save_html(OUT / "control_report.html", [f1, f2, f3, f4], title="PID on a motor, pure pursuit on a track",
                     notes=["Computed with controller.py (%s)." % ("the reference solution" if SOLUTION else "your code"),
                            "Gains found by twiddle: Kp = %.2f, Ki = %.2f, Kd = %.3f. Watch the second step: the "
                            "motor is flat out at 12 V for a while, so the textbook PID's integral winds up and the "
                            "shaft overshoots badly; RobustPID stops integrating while saturated. P control never "
                            "cancels the load that arrives at 4 s; both PIDs do." % (kp, ki, kd),
                            "On the track, a short lookahead hugs the line but turns hard; a long one is smooth but "
                            "cuts the corners of the hairpin. The robot uses its true position here; Modules 6 and 7 "
                            "replace that with an estimate."],
                     table=rows, open_browser="--open" in sys.argv)
    print("Report written to:", path)


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as e:
        print("Not yet! The demo needs every task finished. The first unfinished one it reached: %s" % e)
        print("Run 'python3 check.py p05' to see progress, or add --solution to see the finished report.")
        sys.exit(1)
