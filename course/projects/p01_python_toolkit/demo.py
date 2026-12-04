"""Project 1 demo: analyse a robot's sensor log and draw a report.

Run it from the projects folder:
    python3 p01_python_toolkit/demo.py              uses YOUR code
    python3 p01_python_toolkit/demo.py --solution   uses the reference solution
Add --open to open the report in your browser automatically.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from robolib import use_project            # noqa: E402
from robolib.plot import Figure, save_html  # noqa: E402

SOLUTION = use_project(__file__)
HERE = Path(__file__).resolve().parent
OUT = HERE / "out"


def main():
    import toolkit
    import logtools
    from robot import Robot

    rows, bad = logtools.parse_log(HERE / "data" / "sensor_log.csv")
    OUT.mkdir(exist_ok=True)
    report = logtools.write_report(rows, bad, OUT / "summary.json")

    times = [r["time"] for r in rows]
    dist = [r["distance"] for r in rows]
    batt = [r["battery"] for r in rows]
    window = 5
    smooth = toolkit.moving_average(dist, window)
    t_smooth = times[window // 2: window // 2 + len(smooth)]
    i_close, d_close = toolkit.closest_obstacle(dist)
    stats = toolkit.summarize(dist)
    near = toolkit.count_close(dist, 0.5)
    runtime = toolkit.battery_runtime_hours(5000, 1200, reserve=0.2)

    f1 = Figure("Distance to the nearest obstacle", xlabel="time (s)", ylabel="distance (m)")
    f1.line(times, dist, label="raw readings", color="#c9c1b6", width=1.5)
    f1.line(t_smooth, smooth, label="moving average of %d" % window, color="#ff5a1f", width=2.5)
    f1.hline(0.5, label="0.5 m caution line")
    f1.scatter([times[i_close]], [d_close], label="closest point", color="#1d5bbd", r=5)

    f2 = Figure("Battery level", xlabel="time (s)", ylabel="battery (%)")
    f2.line(times, batt, label="battery", color="#12804a")

    r = Robot("Spiral")
    for i in range(10):
        r.forward(0.5 + 0.4 * i)
        r.turn(90)
    f3 = Figure("A Robot object driving a square spiral", xlabel="x (m)", ylabel="y (m)", equal=True)
    f3.path(r.history, label="path from robot.history", color="#ff5a1f")
    f3.robot(r.x, r.y, __import__("math").radians(r.heading_deg), size=0.35, label="final pose")

    table = [["Measure", "Value"],
             ["good rows", report["rows"]], ["bad rows skipped", report["bad_rows"]],
             ["duration (s)", report["duration_s"]], ["closest obstacle (m)", report["closest_m"]],
             ["readings closer than 0.5 m", near], ["mean distance (m)", round(stats["mean"], 3)],
             ["battery used (%)", report["battery_used"]],
             ["battery runtime at 1.2 A, 20% reserve", toolkit.format_duration(runtime)],
             ["spiral robot odometer (m)", round(r.odometer, 2)]]
    path = save_html(OUT / "sensor_report.html", [f1, f2, f3], title="Sensor log report",
                     notes=["A 60-second log from a robot approaching a wall, turning, passing a box and "
                            "docking. Made by Project 1 (%s)." % ("reference solution" if SOLUTION else "your code")],
                     table=table, open_browser="--open" in sys.argv)
    print("Good rows: %d, bad rows: %d, closest obstacle %.3f m at t=%.1f s" % (len(rows), bad, d_close, times[i_close]))
    print("Report written to:", path)


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as e:
        print("Not yet! The demo needs every task finished. The first unfinished one it reached: %s" % e)
        print("Run 'python3 check.py p01' to see progress, or add --solution to see the finished report.")
        sys.exit(1)
