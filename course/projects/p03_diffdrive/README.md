# Project 3: Diff-drive simulator and odometry

You will write the code that sits between a mobile robot's brain and its wheels: converting encoder ticks and echo times into distances, wheel speeds into motion and back, simulating the robot's pose step by step, and estimating where it is from its encoders alone. Then you will watch that estimate drift, which is the reason the rest of the course exists. Each task matches a lesson in Module 3.

**File you edit:** `diffdrive.py` (Tasks 1–8).
**Files you can read but should not edit:** `tests/`, `solution/`, `demo.py`, and the simulator in `../robolib/drive.py`.

## How to work

1. From the `projects` folder, run `python3 check.py p03`. Every task fails at first. That is expected.
2. Read the docstring of the next function, replace the `raise NotImplementedError(...)` line with your code, and run the check again. Add `-v` for details.
3. Draw pictures. For Tasks 5 to 8, a quick sketch of the robot from above, with both wheels and the direction of turning, settles most sign mistakes.
4. Stuck for more than 20 minutes? Re-read the lesson section, then peek at `solution/`.

## Tasks

| Task | Lesson | What you write |
|---|---|---|
| 1 | 1 | `ticks_to_distance`: encoder ticks to metres rolled |
| 2 | 1 | `ultrasonic_distance`: echo time and air temperature to distance |
| 3 | 1 | `motor_command`: wanted speed to a PWM duty cycle, saturated to ±1 |
| 4 | 2 | `integrate_gyro`: gyro turn rates to a list of headings (Euler integration) |
| 5 | 3 | `body_velocity`: wheel speeds to (v, ω) |
| 6 | 3 | `wheel_speeds`: (v, ω) back to wheel speeds |
| 7 | 3 | `step_pose`: move a pose by one time step with the midpoint heading |
| 8 | 3 | the `Odometry` class: dead reckoning from encoder ticks |

## The demo

When all eight tasks pass, run:

```console
python3 p03_diffdrive/demo.py --open
```

A simulated robot from `robolib/drive.py` drives three laps of a 3 m × 2 m patrol loop. Like a real robot it is slightly wrong: its right wheel is 0.5% bigger than the software believes, its wheels slip a little and its gyro has a small bias. Your `wheel_speeds` turns the route into wheel commands, your `Odometry` tracks the encoder ticks, and your `integrate_gyro` and `ticks_to_distance` build a second estimate from the gyro and the encoders together. The report in `p03_diffdrive/out/odometry_report.html` shows:

- the planned route, the true path and both estimates (wheel odometry looks perfect against the plan and is still wrong)
- position error against distance driven
- heading error over time: steady drift from the wheel-size error, slower drift from the gyro bias
- the wheel commands for the first lap

Add `--solution` to see the finished report.

## Stretch goals

- **Calibrate.** Odometry thinks it went round the loop exactly. Change `Odometry` to accept separate left and right wheel radii, then find the right-wheel radius that makes odometry match the truth after one lap. This is how real robots are calibrated, using a measured square instead of a simulator.
- Change `right_scale`, `slip` and `gyro_bias` in the demo and see which error dominates. How small must the gyro bias be to beat wheel odometry over 10 laps?
- Add a **turn-in-place** test: spin the robot ten full turns and compare the heading from wheel odometry with the heading from the gyro.
- Write `drive_square(sim, odo, side)` that drives a square using odometry feedback (drive until `odo.distance` grows by `side`, turn until the heading grows by 90°) instead of fixed times. Does the square close better?

## Portfolio angle

Drift plots like these are a classic part of robotics interviews and write-ups: they show you understand why robots need sensor fusion. In your README, show the path chart and explain in two sentences why the wheel odometry "looks perfect but is wrong". A fair résumé line: "Built a differential-drive simulator with encoder and gyro models in Python, and quantified odometry drift from wheel-size error, slip and gyro bias."
