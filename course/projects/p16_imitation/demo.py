"""Project 16 demo: learning to drive from demonstrations, following instructions, checking LLM-written
programs, and running the robot as nodes on a mini-ROS with a safety gate.

Run it from the projects folder:
    python3 p16_imitation/demo.py              uses YOUR code
    python3 p16_imitation/demo.py --solution   uses the reference solution
Add --open to open the report in your browser automatically.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from robolib import use_project                                   # noqa: E402
from robolib.plot import Figure, save_html                         # noqa: E402
from robolib.imitsim import OUTER, INNER, LANES, box               # noqa: E402

SOLUTION = use_project(__file__)
HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
COLORS = ["#ff5a1f", "#2f6fdf", "#1f9d55", "#7d756c", "#9b59b6"]


def floor(title, height=430):
    f = Figure(title, "x (m)", "y (m)", width=720, height=height, equal=True, xlim=(-0.5, 10.5), ylim=(-0.5, 8.6))
    x0, y0, x1, y1 = OUTER
    f.polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill="none", stroke="#17140f")
    x0, y0, x1, y1 = INNER
    f.polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill="rgba(23,20,15,0.12)", stroke="#17140f")
    return f


def draw_run(f, r, label, color):
    f.path([(p[0], p[1]) for p in r["poses"]], label=label, color=color)
    end = r["poses"][-1]
    if r["crashed"]:
        f.circle(end[0], end[1], 0.18, stroke=color, width=2.5)


def main():
    import imitation as I
    import minros as M
    OUT.mkdir(exist_ok=True)
    figs, notes = [], ["Computed with imitation.py and minros.py (%s)." % ("the reference solution" if SOLUTION else "your code")]

    # ---- behaviour cloning versus the fixes
    perfect = I.record_demos(4)                                              # Task 1
    methods = [
        ("Cloning, 4 perfect demos", perfect, None),
        ("Cloning, 16 perfect demos", I.record_demos(16), None),
        ("Cloning, 16 demos from varied starts", I.record_demos(16, spread=1.0), None),
        ("Cloning, 4 demos with noise injection", I.record_demos(4, inject=0.5), None),
        ("DAgger, 4 rounds from the 4 perfect demos", perfect, "dagger"),
    ]
    table = [["Method", "Training pairs", "Crashed (10 tests)", "Mean distance (m)", "Mean lane error (m)"]]
    policies = {}
    for name, data, how in methods:
        if how == "dagger":
            pol, sizes = I.dagger(data)                                       # Task 4
            n = sizes[-1]
        else:
            pol, n = I.train_bc(data), len(data)                              # Task 2
        ev = I.evaluate(pol)                                                  # Task 3
        policies[name] = pol
        table.append([name, str(n), "%d of 10" % round(10 * ev["crash_rate"]),
                      "%.1f" % (ev["mean_steps"] * 0.06), "%.2f" % ev["mean_error"]])

    f = floor("Test drive from the same start (1.5 laps of the loop if nothing goes wrong)")
    for (name, _d, _h), col in zip(methods[:1] + methods[3:], [COLORS[0], COLORS[2], COLORS[1]]):
        draw_run(f, I.rollout(policies[name], seed=104), name, col)
    figs.append(f)

    curve = []
    for k in range(5):
        pol, sizes = I.dagger(perfect, iterations=k)
        ev = I.evaluate(pol)
        curve.append((k, ev["crash_rate"], ev["mean_steps"] * 0.06))
    f = Figure("DAgger: mean distance before a crash over 10 tests (36 m = no crash)",
               "DAgger round (0 = plain behaviour cloning)", "mean distance (m)", height=300)
    f.line([c[0] for c in curve], [c[2] for c in curve], label="mean distance", color=COLORS[0])
    f.scatter([c[0] for c in curve], [c[2] for c in curve], color=COLORS[0], r=4)
    figs.append(f)

    # ---- following instructions
    sets = {text: I.record_demos(3, seed=i, spread=0.3, inject=0.5, lane=LANES[lane])
            for i, (text, lane) in enumerate(I.INSTRUCTIONS.items())}
    w = I.train_conditioned(sets)                                             # Tasks 5-6
    f = floor("One policy, three instructions (dashed: unseen wording)")
    lane_rows = []
    tests = [("keep left", "left"), ("keep right", "right"), ("stay in the middle", "middle"),
             ("hug the left side", "left"), ("keep to the right", "right"), ("drive near the inner wall", "left")]
    for k, (text, lane) in enumerate(tests):
        r = I.rollout(I.instructed_policy(w, text), seed=1, steps=400, lane=LANES[lane])
        lane_rows.append((text, lane, r["mean_error"], r["crashed"]))
        if k < 3:
            draw_run(f, r, '"%s"' % text, COLORS[k])
        elif k == 5:
            f.path([(p[0], p[1]) for p in r["poses"]], label='"%s"' % text, color=COLORS[3], dash="6 5")
    figs.append(f)

    # ---- checking programs written by a language model
    programs = [
        ("Patrol", "for i in range(2):\n    drive('left', 12)\n    say('lap done')\nstop()"),
        ("Helpful but unsafe", "import time\ndrive('middle', 24)\ntime.sleep(5)\nstop()"),
        ("Invented skill", "drive('right', 6)\nfly_to('dock')\nstop()"),
        ("Never ends", "while True:\n    drive('left', 1)"),
    ]
    skills = {"drive": lambda lane, metres: None, "stop": lambda: None, "say": lambda text: None}
    prog_notes = []
    for name, src in programs:
        problems = I.check_program(src, set(skills))                          # Task 7
        if problems:
            prog_notes.append("%s: rejected (%s)" % (name, "; ".join(problems)))
        else:
            calls = I.run_program(src, skills)
            prog_notes.append("%s: accepted, ran %d skill calls: %s" % (name, len(calls), ", ".join(c[0] for c in calls)))

    # ---- the robot as nodes on a mini-ROS
    dagger_policy = policies["DAgger, 4 rounds from the 4 perfect demos"]

    def ros_run(gate_on, obstacle, hang_at=None, seconds=20.0):
        bus, ex = M.Bus(), M.Executor()                                      # Tasks 8-9
        sim = M.SimNode(bus, ex, (3.0, 1.0, 0.0), obstacles=box(*obstacle) if obstacle else ())
        node = M.PolicyNode(bus, dagger_policy, out_topic="/cmd_vel_raw" if gate_on else "/cmd_vel")
        gate = M.SafetyGate(bus, ex) if gate_on else None                     # Task 10
        rec = M.Recorder(bus, ex, ["/cmd_vel", "/pose"])
        t = 0.0
        while t < seconds - 1e-9:
            if hang_at is not None and abs(t - hang_at) < 1e-9:
                node.stop()
            ex.spin(0.5)
            t += 0.5
        return sim, gate, rec, bus
    obstacle = (5.6, 0.55, 6.0, 1.45)
    runs = [("No gate, box in the corridor", False, obstacle, None), ("Safety gate, box in the corridor", True, obstacle, None),
            ("Safety gate, policy hangs at 8 s", True, None, 8.0)]
    f = Figure("Speed command sent to the motors (mini-ROS topic /cmd_vel)", "time (s)", "speed (m/s)", height=320, ylim=(-0.05, 1.0))
    ros_rows = []
    for k, (name, gate_on, obs, hang) in enumerate(runs):
        sim, gate, rec, bus = ros_run(gate_on, obs, hang)
        ts = [t for t, _ in rec.log["/cmd_vel"]]
        vs = [m[0] for _, m in rec.log["/cmd_vel"]]
        f.line(ts, [v + 0.015 * k for v in vs], label=name, color=COLORS[k])
        poses = [m for _, m in rec.log["/pose"]]
        ros_rows.append((name, sim.crashed, sim.pose, gate.stops if gate else None, bus.topics(), poses))
    figs.append(f)
    f = floor("The mini-ROS runs on the floor plan (the box is the red square)")
    f.polygon([(obstacle[0], obstacle[1]), (obstacle[2], obstacle[1]), (obstacle[2], obstacle[3]), (obstacle[0], obstacle[3])],
              fill="rgba(214,48,49,0.45)", stroke="#d63031")
    for k, row in enumerate(ros_rows[:2]):
        f.path([(p[0], p[1]) for p in row[5]], label=row[0], color=COLORS[k])
        if row[1]:
            f.circle(row[2][0], row[2][1], 0.18, stroke=COLORS[k], width=2.5)
    figs.append(f)

    bc, dg = table[1], table[5]
    notes += [
        "The robot drives round a 2 m wide corridor loop at 0.6 m/s, choosing only its turn rate, from five range "
        "readings. Each test drives up to 600 steps (36 m, 1.5 laps) with random motor noise, from a start up to 0.3 m "
        "off the centre line. The expert steers with pure pursuit using the robot's true pose.",
        "Behaviour cloning from 4 perfect demonstrations crashed in %s tests, after %s m on average: the demonstrations "
        "never leave the centre line, so the policy never saw how to recover from a drift. More of the same data barely "
        "helps (16 demos: %s), and more varied starts help only a little (%s). Noise injection during the demonstrations "
        "(%s) and DAgger (%s) teach recovery: both drive every test without a crash."
        % (bc[2], bc[3], table[2][2], table[3][2], table[4][2], dg[2]),
        "DAgger let the learner drive and asked the expert what it should have done in the states it actually reached. "
        "Mean distance before a crash, rounds 0 to 4: %s m." % ", ".join("%.1f" % c[2] for c in curve),
        "Instruction following (one linear policy, the instruction encoded as a bag of words): " + "; ".join(
            '"%s" -> %.2f m from the %s lane%s' % (t, e, lane, ", crashed" if c else "") for t, lane, e, c in lane_rows) +
        ". It follows the training instructions and new wordings that share their words, but \"drive near the inner "
        "wall\" uses none of the words it knows, so it is ignored: the policy matched words, not meaning.",
        "LLM-written programs, checked before running (Task 7):\n" + "\n".join(prog_notes),
    ]
    for name, crashed_, pose, stops, topics, _p in ros_rows:
        notes.append("mini-ROS, %s: %s at x = %.2f m%s." % (
            name, "crashed" if crashed_ else "stopped safely" if stops and (stops["obstacle"] or stops["timeout"] > 1) else "running",
            pose[0], "" if stops is None else "; gate stops: %d obstacle, %d timeout" % (stops["obstacle"], stops["timeout"])))
    notes.append("Topics in the gated graph: " + ", ".join(ros_rows[1][4]) + ".")

    path = save_html(OUT / "imitation_report.html", figs, title="Imitation learning and a mini-ROS",
                     notes=notes, table=table, open_browser="--open" in sys.argv)
    for row in table:
        print("  %-44s %-15s %-19s %-18s %s" % tuple(row))
    print("  DAgger rounds 0-4, mean distance (m):", [round(c[2], 1) for c in curve])
    for t, lane, e, c in lane_rows:
        print("  %-28s %-7s lane error %.2f%s" % ('"%s"' % t, lane, e, "  CRASHED" if c else ""))
    for n in prog_notes:
        print("  " + n.replace("\n", " "))
    for n in notes[-4:]:
        print("  " + n)
    print("Report written to:", path)


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as e:
        print("Not yet! The demo needs every task finished. The first unfinished one it reached: %s" % e)
        print("Run 'python3 check.py p16' to see progress, or add --solution to see the finished report.")
