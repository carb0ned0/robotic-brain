"""Project 6 demo: from a lost robot in a corridor to odometry + GPS fusion on a field.

Run it from the projects folder:
    python3 p06_kalman/demo.py              uses YOUR fusion.py
    python3 p06_kalman/demo.py --solution   uses the reference solution
Add --open to open the report in your browser automatically.

1. A Bayes filter localizes a robot in a corridor of doors (Tasks 3 and 4).
2. A stationary GPS log gives the sensor's noise; a 1-D Kalman filter averages it (Tasks 1, 2, 5).
3. A simulated robot with mismatched wheels drives two laps of a 20 m x 10 m field.
   Odometry drifts, GPS is noisy and sometimes wildly wrong; a constant-velocity
   KalmanFilter smooths GPS alone (Task 6) and PoseEKF fuses both (Tasks 7 and 8).
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from robolib import use_project                                      # noqa: E402
from robolib.plot import Figure, save_html                            # noqa: E402
from robolib.drive import DiffDriveSim, course_segments, ticks_to_distance, wheel_speeds  # noqa: E402

SOLUTION = use_project(__file__)
HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
WHEEL_R, BASE, TPR = 0.05, 0.3, 360
GPS_SIGMA = 1.5


def corridor(F):
    doors, n = [2, 6, 7, 15, 21, 22, 26], 30
    rnd = random.Random(4)
    belief, truth, rows = [1.0 / n] * n, 9, []
    for _ in range(14):
        truth = (truth + 1) % n
        saw = (truth in doors) if rnd.random() < 0.85 else (truth not in doors)
        belief = F.histogram_predict(belief, {0: 0.05, 1: 0.9, 2: 0.05})                        # Task 4
        belief = F.histogram_update(belief, [0.85 if (c in doors) == saw else 0.15 for c in range(n)])  # Task 3
        rows.append(list(belief))
    f = Figure("Bayes filter in a corridor: belief per cell (darker = more likely), one row per step",
               "cell", "step", height=380, xlim=(0, n), ylim=(0, len(rows)))
    f.grid(rows, low=0.0, high=max(max(r) for r in rows), color=(255, 90, 31))
    for d in doors:
        f.text(d + 0.15, len(rows) + 0.3, "door", size=10)
    return f, belief.index(max(belief)) == truth, max(belief)


def main():
    import fusion as F
    OUT.mkdir(exist_ok=True)
    f0, found, peak = corridor(F)

    # ---- 2. what is the GPS noise? log it while standing still
    rnd = random.Random(8)
    log = [rnd.gauss(0.0, GPS_SIGMA) for _ in range(400)]
    mean, var = F.mean_and_variance(log)                                                   # Task 1
    sigma = math.sqrt(var)
    bins = [-5 + 0.5 * k for k in range(21)]
    counts = [sum(1 for v in log if b - 0.25 <= v < b + 0.25) for b in bins]
    f1 = Figure("Stationary GPS log (x error): histogram and the fitted Gaussian", "error (m)", "readings per 0.5 m bin", height=320)
    f1.bars(bins, counts, color="#d9d1c6", label="400 readings")
    xs = [-5 + 0.05 * k for k in range(201)]
    f1.line(xs, [400 * 0.5 * F.gaussian_pdf(x, mean, sigma) for x in xs], label="Gaussian, sigma = %.2f m" % sigma,  # Task 2
            color="#ff5a1f")
    mu, v, mus, sds = 0.0, 100.0, [], []
    for z in log[:60]:
        mu, v = F.kalman_update_1d(mu, v, z, var)                                          # Task 5
        mu, v = F.kalman_predict_1d(mu, v, 0.0, 0.0)
        mus.append(mu)
        sds.append(math.sqrt(v))
    f2 = Figure("1-D Kalman filter on the stationary log",
                "reading number", "metres", height=300)
    f2.scatter(list(range(1, 61)), log[:60], label="readings", color="#d9d1c6", r=2.5)
    f2.line(list(range(1, 61)), mus, label="estimate", color="#ff5a1f")
    f2.line(list(range(1, 61)), [m_ + 2 * s for m_, s in zip(mus, sds)], label="estimate + 2 sigma", color="#1d5bbd", dash="5 4")
    f2.line(list(range(1, 61)), [m_ - 2 * s for m_, s in zip(mus, sds)], label="estimate - 2 sigma", color="#1d5bbd", dash="5 4")

    # ---- 3. the field: odometry, GPS, and fusion
    r = var                                                                                 # measured, not assumed
    sim = DiffDriveSim(wheel_radius=WHEEL_R, wheel_base=BASE, ticks_per_rev=TPR, right_scale=1.003, slip=0.03,
                       max_wheel_speed=1.2, seed=6)
    ekf = F.PoseEKF((0.0, 0.0, 0.0))
    ekf_raw = F.PoseEKF((0.0, 0.0, 0.0))
    cv = F.KalmanFilter([0.0, 0.0, 0.0, 0.0], [[25.0 if i == j else 0.0 for j in range(4)] for i in range(4)])
    odo = [0.0, 0.0, 0.0]
    dt, t, k = 0.05, 0.0, 0
    paths = {"truth": [], "odometry": [], "EKF": []}
    gps_pts, errs, rejected, outliers = [], {"odometry": [], "GPS": [], "GPS + Kalman": [], "EKF, no gate": [], "EKF": []}, 0, 0
    times = []
    q_d = (0.03 * 0.05) ** 2                                                                 # 3% of each 5 cm step
    q_th = 0.003 ** 2
    for v_cmd, w_cmd, seconds in course_segments(laps=2, straight_a=20.0, straight_b=10.0, radius=3.0, speed=0.8):
        vl, vr = wheel_speeds(v_cmd, w_cmd, BASE)
        for _ in range(int(round(seconds / dt))):
            tl, tr = sim.step(vl, vr, dt)
            dl, dr = ticks_to_distance(tl, TPR, WHEEL_R), ticks_to_distance(tr, TPR, WHEEL_R)
            d, dth = (dl + dr) / 2, (dr - dl) / BASE
            m = odo[2] + dth / 2
            odo = [odo[0] + d * math.cos(m), odo[1] + d * math.sin(m), odo[2] + dth]
            ekf.predict(d, dth, q_d, q_th)                                                 # Task 7
            ekf_raw.predict(d, dth, q_d, q_th)
            A = [[1, 0, dt, 0], [0, 1, 0, dt], [0, 0, 1, 0], [0, 0, 0, 1]]
            qa = 0.3 ** 2
            Q = [[qa * dt ** 4 / 4 if i == j else 0 for j in range(4)] for i in range(4)]
            for i in (0, 1):
                Q[i + 2][i + 2] = qa * dt ** 2
                Q[i][i + 2] = Q[i + 2][i] = qa * dt ** 3 / 2
            cv.predict(A, Q)                                                                # Task 6
            k += 1
            t += dt
            x, y, _ = sim.pose
            if k % 20 == 0:                                                                  # GPS once a second
                zx, zy = x + rnd.gauss(0, GPS_SIGMA), y + rnd.gauss(0, GPS_SIGMA)
                if rnd.random() < 0.08:                                                      # a multipath jump
                    zx += rnd.choice((-1, 1)) * 20.0
                    outliers += 1
                gps_pts.append((zx, zy))
                rejected += 0 if ekf.update_gps(zx, zy, r) else 1                           # Task 8
                ekf_raw.update_gps(zx, zy, r, gate=None)
                cv.update([zx, zy], [[1, 0, 0, 0], [0, 1, 0, 0]], [[r, 0], [0, r]])        # Task 6
                times.append(t)
                errs["odometry"].append(math.hypot(odo[0] - x, odo[1] - y))
                errs["GPS"].append(math.hypot(zx - x, zy - y))
                errs["GPS + Kalman"].append(math.hypot(cv.x[0] - x, cv.x[1] - y))
                errs["EKF, no gate"].append(math.hypot(ekf_raw.x[0] - x, ekf_raw.x[1] - y))
                errs["EKF"].append(math.hypot(ekf.x[0] - x, ekf.x[1] - y))
            if k % 5 == 0:
                paths["truth"].append((x, y))
                paths["odometry"].append((odo[0], odo[1]))
                paths["EKF"].append((ekf.x[0], ekf.x[1]))

    f3 = Figure("Two laps of a 20 m x 10 m field", "x (m)", "y (m)", equal=True, height=540)
    f3.scatter([p[0] for p in gps_pts], [p[1] for p in gps_pts], label="GPS fixes", color="#d9d1c6", r=2.5)
    f3.path(paths["truth"], label="where it really went", color="#17140f", width=2.5)
    f3.path(paths["odometry"], label="odometry", color="#a626a4", width=2, dash="6 4")
    f3.path(paths["EKF"], label="EKF: odometry + GPS", color="#ff5a1f", width=2)
    colors = {"odometry": "#a626a4", "GPS": "#d9d1c6", "GPS + Kalman": "#1d5bbd", "EKF, no gate": "#12804a", "EKF": "#ff5a1f"}
    f4 = Figure("Position error, checked once a second", "time (s)", "error (m)", height=360)
    for name, e in errs.items():
        f4.line(times, e, label=name, color=colors[name], width=1.2 if name == "GPS" else 2)
    rows = [["Estimate", "Mean error", "Worst error", "Final error"]]
    for name, e in errs.items():
        rows.append([name, "%.2f m" % (sum(e) / len(e)), "%.2f m" % max(e), "%.2f m" % e[-1]])
    rows.append(["GPS outliers injected / rejected by the gate", str(outliers), str(rejected), ""])
    rows.append(["corridor robot found after 14 steps", "yes" if found else "no", "belief %.2f" % peak, ""])
    path = save_html(OUT / "fusion_report.html", [f0, f1, f2, f3, f4], title="State estimation: Bayes, Kalman and EKF",
                     notes=["Computed with fusion.py (%s)." % ("the reference solution" if SOLUTION else "your code"),
                            "GPS noise was measured from a stationary log (sigma = %.2f m) and that variance was given "
                            "to the filters, which is how r is chosen in practice." % sigma,
                            "Odometry drifts because the right wheel is 0.3%% bigger than the software believes. GPS alone "
                            "is noisy, and %d of its fixes were 20 m multipath jumps. The constant-velocity Kalman filter "
                            "smooths GPS but cannot know about turns until the fixes show them. The EKF uses odometry for "
                            "the short term and GPS for the long term, and its outlier gate throws away the jumps that "
                            "drag the ungated EKF off course." % outliers],
                     table=rows, open_browser="--open" in sys.argv)
    print("EKF mean error %.2f m (odometry %.2f m, GPS %.2f m). Report written to: %s"
          % (sum(errs["EKF"]) / len(errs["EKF"]), sum(errs["odometry"]) / len(errs["odometry"]),
             sum(errs["GPS"]) / len(errs["GPS"]), path))


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as e:
        print("Not yet! The demo needs every task finished. The first unfinished one it reached: %s" % e)
        print("Run 'python3 check.py p06' to see progress, or add --solution to see the finished report.")
        sys.exit(1)
