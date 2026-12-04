# Project 5: PID and pure pursuit

You will write the controllers that turn "where I want to be" into motor commands: a P controller, a step-response analyser, a textbook PID, a robust PID that survives saturation, setpoint jumps and noise, an automatic tuner, and a pure pursuit path follower. Then you will tune a simulated motor and drive a robot round a winding track. Each task matches a lesson in Module 5.

**File you edit:** `controller.py` (Tasks 1–8).
**Files you can read but should not edit:** `tests/`, `solution/`, `demo.py`, and the simulators in `../robolib/control.py` and `../robolib/drive.py`.

## How to work

1. From the `projects` folder, run `python3 check.py p05`. Every task fails at first. That is expected.
2. Read the next docstring, replace the `raise NotImplementedError(...)` line with your code, and run the check again. Add `-v` for details.
3. Work the docstring examples by hand first. For Tasks 6–8, draw the path, the robot and the circle.
4. Stuck for more than 20 minutes? Re-read the lesson section, then peek at `solution/`.

## Tasks

| Task | Lesson | What you write |
|---|---|---|
| 1 | 1 | `PController`: u = Kₚ e |
| 2 | 1 | `step_metrics`: rise time, overshoot, settling time, steady-state error |
| 3 | 2 | `PID`: the textbook controller, with `reset()` |
| 4 | 3 | `RobustPID`: output limits, anti-windup, derivative on measurement, derivative filter |
| 5 | 3 | `twiddle`: tune any parameters against a cost function |
| 6 | 4 | `cross_track_error`: signed distance to a polyline |
| 7 | 4 | `lookahead_point`: where a circle around the robot meets the path |
| 8 | 4 | `pure_pursuit`: steering towards the lookahead point |

## The demo

When all eight tasks pass, run:

```console
python3 p05_control/demo.py --open
```

**Part 1.** A DC motor (`robolib.control.DCMotor`) limited to ±12 V must turn to 1 rad, then 4 rad, then hold against a load that appears at 4 s. Your `twiddle` tunes the gains on a short test, then P, textbook PID and `RobustPID` are compared with your `step_metrics`. Look at the second step: the motor is flat out for a while, the textbook PID's integral winds up, and only `RobustPID` avoids the overshoot. P control never cancels the load.

**Part 2.** A simulated diff-drive robot with slipping, slightly mismatched wheels drives a 23 m winding track with your pure pursuit, using lookaheads of 0.3, 0.8 and 1.6 m. The report in `p05_control/out/control_report.html` shows the paths, the cross-track error along the track, and a table of results.

Add `--solution` to see the finished report.

## Stretch goals

- **Speed-scaled lookahead.** Use L = 0.3 + 0.8 v, and slow down when the curvature is large. Can you finish faster with the same worst-case error?
- **Noise and delay.** Increase the motor's `noise` and add a one-step delay to the measurement. Retune with `twiddle`, adding a penalty on voltage changes to the cost.
- **Cascade.** Control the motor's *speed* with one PI loop, and its position with an outer P loop that commands the speed. Compare with the single PID.
- **Stanley.** Implement the Stanley controller and compare it with pure pursuit on the same track.

## Portfolio angle

A plot of windup with and without clamping, plus the track chart, tells an interviewer you have met real control problems, not just the formula. A fair résumé line: "Implemented PID with anti-windup, derivative filtering and coordinate-descent auto-tuning on a simulated DC motor, and a pure pursuit path follower; characterised tracking error against lookahead distance."
