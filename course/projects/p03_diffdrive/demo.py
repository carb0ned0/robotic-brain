"""Project 3 demo: drive a robot with imperfect wheels and watch its odometry drift.

Run it from the projects folder:
    python3 p03_diffdrive/demo.py              uses YOUR diffdrive.py
    python3 p03_diffdrive/demo.py --solution   uses the reference solution
Add --open to open the report in your browser automatically.

A simulated robot (robolib.drive.DiffDriveSim) drives three laps of a 3 m x 2 m
patrol loop. Its right wheel is 0.5% bigger than the software believes, its
wheels slip a little, and its gyro has a small bias. Your code turns the planned
route into wheel commands, runs odometry on the encoder ticks, and integrates
the gyro; the report compares every estimate with where the robot really went.
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from robolib import use_project                        # noqa: E402
from robolib.plot import Figure, save_html              # noqa: E402
from robolib.drive import DiffDriveSim, course_segments  # noqa: E402

SOLUTION = use_project(__file__)
HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
DT = 0.02                                   # 50 Hz control loop
WHEEL_R, BASE, TPR, MAX_SPEED = 0.05, 0.3, 360, 0.8


def main():
    import diffdrive as D
    OUT.mkdir(exist_ok=True)
    sim = DiffDriveSim(wheel_radius=WHEEL_R, wheel_base=BASE, ticks_per_rev=TPR,
                       right_scale=1.005, slip=0.02, gyro_bias=0.001, gyro_noise=0.02, seed=3)
    odo = D.Odometry(WHEEL_R, TPR, BASE)                                   # Task 8
    plan = (0.0, 0.0, 0.0)
    planned, truth, wheel_est = [plan], [sim.pose], [odo.pose]
    ticks, rates, cmd_t, cmd_l, cmd_r = [], [], [], [], []
    duty_max, t = 0.0, 0.0
    for v, omega, seconds in course_segments(laps=3):
        vl, vr = D.wheel_speeds(v, omega, BASE)                           # Task 6
        bv, bw = D.body_velocity(vl, vr, BASE)                            # Task 5 (a round-trip check)
        if abs(bv - v) > 1e-9 or abs(bw - omega) > 1e-9:
            print("Warning: body_velocity(wheel_speeds(v, omega)) does not give back (v, omega).")
        duty_max = max(duty_max, abs(D.motor_command(vl, MAX_SPEED)), abs(D.motor_command(vr, MAX_SPEED)))  # Task 3
        for _ in range(round(seconds / DT)):
            if t < 33:
                cmd_t.append(t)
                cmd_l.append(vl)
                cmd_r.append(vr)
            tl, tr = sim.step(vl, vr, DT)              # the robot moves; the encoders count ticks
            ticks.append((tl, tr))
            rates.append(sim.gyro())
            odo.update(tl, tr)
            plan = D.step_pose(plan, v, omega, DT)                         # Task 7: the route as planned
            planned.append(plan)
            truth.append(sim.pose)
            wheel_est.append(odo.pose)
            t += DT

    # Gyro-aided odometry: heading from the gyro (Task 4), distance from the encoders (Task 1).
    headings = D.integrate_gyro(rates, DT)
    x = y = 0.0
    gyro_est = [(0.0, 0.0, 0.0)]
    for i, (tl, tr) in enumerate(ticks):
        d = (D.ticks_to_distance(tl, TPR, WHEEL_R) + D.ticks_to_distance(tr, TPR, WHEEL_R)) / 2
        mid = (headings[i] + headings[i + 1]) / 2
        x += d * math.cos(mid)
        y += d * math.sin(mid)
        gyro_est.append((x, y, headings[i + 1]))

    # Errors against the truth, against distance driven and time.
    every = 10
    dist, err_w, err_g, times, herr_w, herr_g = [], [], [], [], [], []
    travelled = 0.0
    for i in range(0, len(truth)):
        if i:
            travelled += math.hypot(truth[i][0] - truth[i - 1][0], truth[i][1] - truth[i - 1][1])
        if i % every == 0 or i == len(truth) - 1:
            dist.append(travelled)
            times.append(i * DT)
            err_w.append(math.hypot(wheel_est[i][0] - truth[i][0], wheel_est[i][1] - truth[i][1]))
            err_g.append(math.hypot(gyro_est[i][0] - truth[i][0], gyro_est[i][1] - truth[i][1]))
            herr_w.append(math.degrees(wheel_est[i][2] - truth[i][2]))
            herr_g.append(math.degrees(gyro_est[i][2] - truth[i][2]))

    def xy(path):
        return [(p[0], p[1]) for p in path[::every]] + [(path[-1][0], path[-1][1])]

    f1 = Figure("Three laps of the patrol loop: where the robot went, and what it believed", "x (m)", "y (m)",
                equal=True, height=540, xlim=(-1.6, 4.6), ylim=(-1.4, 5.6))
    f1.path(xy(planned), label="planned route (step_pose)", color="#d9d1c6", width=6)
    f1.path(xy(truth), label="where it really went", color="#17140f", width=2)
    f1.path(xy(wheel_est), label="wheel odometry (Odometry)", color="#ff5a1f", width=2, dash="7 5")
    f1.path(xy(gyro_est), label="encoders + gyro (integrate_gyro)", color="#1d5bbd", width=2)
    f1.robot(truth[-1][0], truth[-1][1], truth[-1][2], size=0.22, color="#17140f", label="the robot at the end")
    f1.scatter([0], [0], label="start", color="#12804a", r=6)

    f2 = Figure("Position error grows with distance", "distance driven (m)", "error (m)")
    f2.line(dist, err_w, label="wheel odometry", color="#ff5a1f")
    f2.line(dist, err_g, label="encoders + gyro", color="#1d5bbd")

    f3 = Figure("Heading error over time", "time (s)", "heading error (degrees)")
    f3.line(times, herr_w, label="wheel odometry: a 0.5% bigger wheel", color="#ff5a1f")
    f3.line(times, herr_g, label="integrated gyro: a small bias", color="#1d5bbd")
    f3.hline(0.0)

    f4 = Figure("Wheel speed commands for the first lap (wheel_speeds)", "time (s)", "wheel speed (m/s)")
    f4.line(cmd_t, cmd_r, label="right wheel", color="#12804a")
    f4.line(cmd_t, cmd_l, label="left wheel", color="#a626a4", dash="6 4")

    echo = D.ultrasonic_distance(0.0058, temp_c=25.0)                     # Task 2
    table = [["Measure", "Value"],
             ["distance driven", "%.1f m in %.0f s" % (travelled, len(ticks) * DT)],
             ["final error, wheel odometry", "%.2f m and %.1f degrees" % (err_w[-1], herr_w[-1])],
             ["final error, encoders + gyro", "%.2f m and %.1f degrees" % (err_g[-1], herr_g[-1])],
             ["odometry's own distance count", "%.2f m" % odo.distance],
             ["largest motor duty cycle (max speed 0.8 m/s)", "%.2f" % duty_max],
             ["an ultrasonic echo of 5.8 ms at 25 C", "%.3f m away" % echo]]
    path = save_html(OUT / "odometry_report.html", [f1, f2, f3, f4], title="Odometry drift on a patrol loop",
                     notes=["Computed with diffdrive.py (%s) driving robolib's simulated robot." %
                            ("the reference solution" if SOLUTION else "your code"),
                            "Wheel odometry lies almost exactly on the planned route: the encoders measure precisely "
                            "what the motors did. But the right wheel is 0.5% bigger than the software believes, so the "
                            "robot itself curves left and its heading error grows lap after lap. A gyro measures turning "
                            "directly, so it is not fooled by wheel size, though its small bias still drifts slowly. "
                            "Combining sensors like this, and correcting with absolute measurements, is what Modules 6 "
                            "and 7 are about."],
                     table=table, open_browser="--open" in sys.argv)
    print("Drove %.1f m. Final position error: wheel odometry %.2f m, encoders + gyro %.2f m."
          % (travelled, err_w[-1], err_g[-1]))
    print("Report written to:", path)


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as e:
        print("Not yet! The demo needs every task finished. The first unfinished one it reached: %s" % e)
        print("Run 'python3 check.py p03' to see progress, or add --solution to see the finished report.")
        sys.exit(1)
