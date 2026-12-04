# Project 4: An arm that draws

You will write a small kinematics library for planar robot arms: where the arm can reach, where its hand is for given joint angles, how fast the hand moves when the joints turn, and, hardest of all, which joint angles put the hand on a target. Then your arm draws a square, a circle and a star. Each task matches a lesson in Module 4.

**File you edit:** `arm.py` (Tasks 1–7).
**Files you can read but should not edit:** `tests/`, `solution/`, `demo.py`.

## How to work

1. From the `projects` folder, run `python3 check.py p04`. Every task fails at first. That is expected.
2. Read the next docstring, replace the `raise NotImplementedError(...)` line with your code, and run the check again. Add `-v` for details.
3. Test with poses you can picture: all zeros (arm straight along x), then 90° at one joint. Sketch the arm on paper.
4. Stuck for more than 20 minutes? Re-read the lesson section, then peek at `solution/`.

## Tasks

| Task | Lesson | What you write |
|---|---|---|
| 1 | 1 | `workspace_radii` and `is_reachable`: the ring the hand can reach |
| 2 | 2 | `forward`: joint angles to the hand pose (x, y, φ), for any number of links |
| 3 | 2 | `joint_positions`: every joint's position, for drawing and collision checks |
| 4 | 2 | `jacobian`: the 2 × n Jacobian, estimated numerically |
| 5 | 3 | `ik_analytic`: exact two-link IK, elbow up or elbow down |
| 6 | 3 | `ik_numeric`: damped least squares IK for any number of links |
| 7 | 3 | `trace`: joint angles that make the hand follow a path |

## The demo

When all seven tasks pass, run:

```console
python3 p04_arm/demo.py --open
```

A two-link arm (links of 0.5 m and 0.35 m) draws a square, a circle and a five-pointed star. Your `trace` solves IK point by point; the demo then runs your `forward` on the answers to see what the pen really drew. The report in `p04_arm/out/arm_report.html` shows:

- the workspace ring, the intended shapes, what was drawn, and snapshots of the arm
- the joint angles while drawing (the sudden steps are the moves between shapes, where a real arm would lift its pen)
- how far numerical IK lands from the exact formula
- det J against the elbow angle: zero when the arm is straight or folded, the singularities

Add `--solution` to see the finished report.

## Stretch goals

- **Joint limits.** Give `ik_numeric` an optional `limits` list and clamp each angle after every step. Draw a shape that needs the arm to reach behind its base and watch what happens.
- **Three links and a level hand.** Add the hand angle φ as a third row of the Jacobian (its derivative is 1 for every joint) and solve for position *and* orientation with a three-link arm.
- **Write your initials.** Design the waypoints for two letters, with pen-up moves between strokes, and draw them.
- **Speed.** Replace the numerical Jacobian with the exact formula for two links and time both versions with `time.perf_counter()`.

## Portfolio angle

A short GIF or the report's first chart with a two-line explanation of forward vs inverse kinematics makes a strong portfolio entry, because IK comes up in nearly every robotics interview. A fair résumé line: "Wrote a planar-arm kinematics library in Python (FK, numerical Jacobian, analytic and damped least squares IK) and used it to trace shapes with sub-micron error."
