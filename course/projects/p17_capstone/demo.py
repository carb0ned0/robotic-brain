"""Project 17 demo: the Warehouse Rover runs the whole evaluation suite, then three "ablations" switch one
part of its brain off at a time to show what each part is worth.

Run it from the projects folder:
    python3 p17_capstone/demo.py              uses YOUR code
    python3 p17_capstone/demo.py --solution   uses the reference solution
Add --open to open the report in your browser automatically, and --seeds N to run the ablations with
N seeds instead of 2 (slower, but a much stronger result: try --seeds 10 on a laptop).
"""
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from robolib import use_project                                   # noqa: E402
from robolib.plot import Figure, save_html                         # noqa: E402
from robolib.plan import shortcut_path                             # noqa: E402
from robolib import rover as R                                     # noqa: E402

SOLUTION = use_project(__file__)
HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
COLORS = ["#ff5a1f", "#2f6fdf", "#1f9d55", "#9b59b6", "#7d756c"]


def floor(title):
    f = Figure(title, "x (m)", "y (m)", width=760, height=470, equal=True, xlim=(0, 12), ylim=(0, 8))
    f.grid(R._BASE.cells, cell=R._BASE.res, color=(23, 20, 15))
    for name, (x, y) in R.PLACES.items():
        f.circle(x, y, 0.08, stroke="#7d756c")
        f.text(x + 0.1, y + 0.12, name, color="#7d756c", size=10)
    for lid, (x, y) in R.LANDMARKS.items():
        f.polygon([(x - 0.07, y - 0.07), (x + 0.07, y - 0.07), (x + 0.07, y + 0.07), (x - 0.07, y + 0.07)],
                  fill="#2f6fdf", stroke="#2f6fdf")
    return f


def traced(scenario, seed=1):
    """make_world, but the world remembers the true poses so the report can draw them."""
    world = R.make_world(scenario, seed)
    world.trace = [world.pose]
    step = world.step

    def recording_step(vl, vr):
        ticks = step(vl, vr)
        world.trace.append(world.pose)
        return ticks
    world.step = recording_step
    return world


def seeds_from_argv(default=2):
    """The ablations run every scenario once per seed: 1, 2, ... N."""
    if "--seeds" in sys.argv:
        return tuple(range(1, int(sys.argv[sys.argv.index("--seeds") + 1]) + 1))
    return tuple(range(1, default + 1))


SEEDS = seeds_from_argv()


def suite(B, seeds=(1,)):
    rows = []
    for seed in seeds:
        for s in R.SCENARIOS:
            world = traced(s, seed)
            rep = B.run_mission(world, s["command"], s.get("start", "charger"))
            ok, reason = R.check_scenario(s, world, rep["question"] is not None)
            rows.append((s, world, rep, ok, reason))
    return rows


def summary(rows):
    runs = [(w, rep) for s, w, rep, ok, _ in rows if rep["estimate"]]
    err = [math.dist(rep["estimate"][:2], w.pose[:2]) for w, rep in runs]
    return (sum(r[3] for r in rows), sum(r[1].collisions for r in rows), sum(err) / len(err), max(err))


def main():
    import brain as B
    OUT.mkdir(exist_ok=True)
    figs = []
    notes = ["Computed with brain.py (%s). The scorecard and the maps use seed 1." %
             ("the reference solution" if SOLUTION else "your code")]

    # ---- the full suite with your Task 10
    rows, s = B.evaluate(R.SCENARIOS)
    table = [["Scenario", "Result", "Time (s)", "Distance (m)", "Replans", "Safety stops", "Pose error (m)",
              "Closest to a wall (m)"]]
    for r in rows:
        table.append([r["name"], "pass" if r["ok"] else "FAIL: " + r["reason"], "%.0f" % r["time"],
                      "%.1f" % r["distance"], str(r["replans"]), str(r["stops"]), "%.3f" % r["pose_error"],
                      "-" if r["min_clearance"] == float("inf") else "%.2f" % r["min_clearance"]])
    notes.append("Scorecard: %d of %d scenarios pass, %d collisions, mean final pose error %.3f m, %.0f s of driving "
                 "in total." % (round(s["success_rate"] * len(rows)), len(rows), s["collisions"],
                                s["mean_pose_error"], s["total_time"]))

    # ---- pictures of three missions
    runs = suite(B, SEEDS)                          # also the "everything on" row of the ablations
    by_name = {sc["name"]: (w, rep) for sc, w, rep, _ok, _r in runs[:len(R.SCENARIOS)]}
    for name, title in [("Two deliveries, any order", "Two deliveries: the order the planner chose"),
                        ("Blocked cross-aisle", "A pallet blocks the planned route: wait, mark it, replan"),
                        ("Person in the aisle", "A person steps into the aisle: stop, wait, go round")]:
        world, rep = by_name[name]
        f = floor(title)
        for x0, y0, x1, y1, _t0, _t1 in R.SCENARIOS[[sc["name"] for sc in R.SCENARIOS].index(name)].get("obstacles", ()):
            f.polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill="rgba(214,48,49,0.35)", stroke="#d63031",
                      label="obstacle")
        for k, p in enumerate(rep["paths"]):
            if p:
                f.path(p, label="planned paths" if k == 0 else None, color=COLORS[4], dash="5 4", width=1.5)
        f.path([(p[0], p[1]) for p in world.trace], label="where the robot really drove", color=COLORS[0])
        f.robot(*world.pose, size=0.35)
        figs.append(f)
        notes.append("%s: legs %s. %s" % (name, " -> ".join("%s (%s)" % (l["to"], l["action"] or "go") for l in rep["legs"]),
                                          "; ".join(m for t, m in world.events if "picked" in m or "put" in m or "charged" in m)))

    # ---- ablations: switch one part off at a time
    n = 8 * len(SEEDS)
    abl = [["Brain", "Runs passed", "Collisions", "Mean pose error (m)", "Worst pose error (m)"]]

    def add(name, res):
        abl.append([name, "%d of %d" % (res[0], n), str(res[1]), "%.3f" % res[2], "%.3f" % res[3]])
    add("Everything on", summary(runs))

    real_update = B.Localizer.update_landmark
    B.Localizer.update_landmark = lambda self, *a, **k: False            # no landmark corrections
    add("No landmarks (odometry + gyro only)", summary(suite(B, SEEDS)))
    B.Localizer.update_landmark = real_update

    real_straighten = B.straighten
    B.straighten = lambda cells: shortcut_path(R.planning_grid(), cells)  # Module 8's corner-cutting shortcuts
    add("Shortcut paths instead of A* corners", summary(suite(B, SEEDS)))
    B.straighten = real_straighten

    real_check = B.SafetyMonitor.check

    def never_stop(self, scan, dt):
        real_check(self, scan, dt)
        self.blocked_time = 0.0
        return "go"
    B.SafetyMonitor.check = never_stop                                    # no safety monitor
    add("No safety monitor", summary(suite(B, SEEDS)))
    B.SafetyMonitor.check = real_check

    notes.append("Ablations (one part switched off at a time; every scenario with seeds %s):\n" % ", ".join(map(str, SEEDS)) +
                 "\n".join("  %s: %s passed, %s collisions, pose error %s m (worst %s m)" % tuple(r) for r in abl[1:]))

    out = save_html(OUT / "p17_report.html", figs, title="Project 17: the Warehouse Rover", notes=notes, table=table,
                    open_browser="--open" in sys.argv)
    print("Scorecard: %d of %d pass, %d collisions, mean pose error %.3f m" %
          (round(s["success_rate"] * len(rows)), len(rows), s["collisions"], s["mean_pose_error"]))
    for r in abl[1:]:
        print("  %-40s %s passed, %s collisions, pose error mean %s m, worst %s m" % tuple(r))
    print("Report written to", out)


if __name__ == "__main__":
    main()
