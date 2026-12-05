# Project 17 (capstone): the Warehouse Rover

Everything in the course, in one robot. An operator types *"bring the blue bin to packing and the spare motor to dock B"*. Your rover understands the command, plans the jobs in a sensible order, checks its battery, drives through a warehouse with shelves, a pillar and people, keeps track of where it is, stops for anything in its way, delivers the items and reports back. It is then scored on a suite of eight scenarios, and you measure what each part of its brain is worth.

**File you edit:** `brain.py` (Tasks 1–10).
**Files you can read but should not edit:** `tests/`, `solution/`, `demo.py`, and `../robolib/rover.py` (the world). Start by reading the docstring of `rover.py`.

## The robot and its world

The warehouse is 12 m × 8 m: a loading area with two docks and a charger on the left, five rows of shelving with staggered cross-aisles, a pillar, an office and a packing station on the right. Sixteen fiducial markers (landmarks) are fixed to the walls, shelf ends and the pillar at known positions.

The rover is a differential-drive robot, 0.4 m across, with a top speed of 0.5 m/s. Its software gets only what a real robot gets:

- **wheel encoder ticks** from `world.step(v_left, v_right)`, which drives for 0.1 s. The wheels are not quite the sizes the software believes, so odometry drifts.
- a **gyro** (`world.gyro()`), with a small bias.
- a **lidar** (`world.lidar()`): 15 beams over the 180° in front, up to 4 m.
- a **camera** that recognises markers (`world.landmarks()`): (id, range, bearing) for each marker in view, within 4 m and ±80°, with noise.
- **actions**: `pick(item)`, `place(item)` and `charge()`, which work only within 0.4 m of the right place.

Driving costs 0.8% of the battery per metre. The robot must never touch anything (its centre must stay 0.2 m from every wall) and must finish with at least 20% battery left. **Robot code never reads `world.pose`**: that is the truth, used only to score the run afterwards.

## How to work

1. In the app, open this project's workspace and press **Run tests**. On a laptop, run `python3 check.py p17` from the `projects` folder. Every task fails at first. That is expected.
2. Work through the tasks in order. Replace each `raise NotImplementedError(...)` line with your code and run the tests again. For `Controller` and `SafetyMonitor`, every method is part of the task, including `__init__`.
3. Algorithms you built in earlier projects come ready-made from `robolib`: A* (`robolib.plan`), the pose EKF (`robolib.estimate`) and pure pursuit (`robolib.control`). The capstone is about connecting them, not rewriting them.
4. Test each layer alone before you connect it to the next: plan a path and print it, drive one leg, then run one mission. Full missions take a fraction of a second each, so experiment freely.
5. Stuck for more than 20 minutes? Re-read the lesson section, then peek at `solution/`.

## Tasks

| Task | Lesson | What you write | Course modules it draws on |
|---|---|---|---|
| 1 | 1 | `parse_command`: text to groups of jobs, or a clarifying question | 12–14 |
| 2 | 1 | `plan_path`: A* on the inflated map, corners only, exact ends | 8 |
| 3 | 1 | `plan_mission`: best job order inside each group, battery reserve | 8, 14 |
| 4 | 1 | `Localizer.predict`: encoders plus gyro into the EKF | 3, 6 |
| 5 | 2 | `Localizer.update_landmark`: range-bearing EKF update with an outlier gate | 6, 7 |
| 6 | 2 | `Controller`: pure pursuit, turn on the spot, slow down at the goal | 3, 5 |
| 7 | 2 | `SafetyMonitor`: stop, slow or go from the lidar; find the blocking cells | 7, 8 |
| 8 | 2 | `drive_leg`: sense, estimate, check, act, and replan when blocked | all |
| 9 | 2 | `run_mission`: from a command to a report, asking when unsure | all |
| 10 | 2 | `evaluate`: the scorecard over the scenario suite | 13–15 |

## The scenarios

| Scenario | What it tests |
|---|---|
| Single delivery | the whole pipeline once |
| Two deliveries, any order | choosing a good order |
| Ordered steps | "then": keep the order the operator gave, end at the charger |
| Low battery | 22% is not enough: charge first |
| Person in the aisle | someone steps in front of the robot for 15 s |
| Blocked cross-aisle | a pallet sits on the planned route for good |
| Worn wheels | wheel-size errors and gyro bias about 2.5 times the usual |
| Unknown place | "dock C" does not exist: ask, do not guess |

## The demo

When all ten tasks pass, run:

```console
python3 p17_capstone/demo.py --open
```

In the app, press **Run demo** in the workspace. It takes about 10 seconds on a laptop, longer in the app on a phone. The report `p17_capstone/out/p17_report.html` shows the scorecard, maps of three missions and four ablations. With the reference solution, the scorecard (seed 1) is:

| Scenario | Result | Time | Distance | Replans | Safety stops | Final pose error | Closest to a wall |
|---|---|---|---|---|---|---|---|
| Single delivery | pass | 19 s | 7.7 m | 0 | 0 | 0.008 m | 0.45 m |
| Two deliveries, any order | pass | 69 s | 31.6 m | 0 | 0 | 0.007 m | 0.37 m |
| Ordered steps | pass | 51 s | 23.7 m | 0 | 0 | 0.004 m | 0.34 m |
| Low battery | pass | 65 s | 23.4 m | 0 | 0 | 0.001 m | 0.41 m |
| Person in the aisle | pass | 53 s | 21.7 m | 1 | 39 | 0.006 m | 0.31 m |
| Blocked cross-aisle | pass | 46 s | 17.4 m | 1 | 49 | 0.005 m | 0.28 m |
| Worn wheels | pass | 33 s | 14.3 m | 0 | 0 | 0.011 m | 0.33 m |
| Unknown place | pass (asked) | 0 s | 0 m | 0 | 0 | | |

(Safety stops count control steps, a tenth of a second each, spent stopped.) The ablations switch off one part at a time. By default they run every scenario with 2 seeds. Eight runs say little (see lesson 2), so here they are with `--seeds 10`, 80 runs for each version of the brain:

| Brain | Runs passed | Collisions | Mean pose error | Worst pose error |
|---|---|---|---|---|
| Everything on | 80 of 80 | 0 | 0.006 m | 0.018 m |
| No landmarks (odometry and gyro only) | 20 of 80 | 49 | 0.561 m | 4.755 m |
| Shortcut paths instead of A* corners | 68 of 80 | 12 | 0.007 m | 0.021 m |
| No safety monitor | 60 of 80 | 30 | 0.006 m | 0.011 m |

What the numbers show:

- **Localisation is what makes the rest possible.** Without landmark corrections the estimate drifts by half a metre on average over a mission (by almost 5 m in the worst run), and a robot that is half a metre from where it thinks it is hits shelves in 1.1 m aisles. The planner and controller are not at fault; they are working from the wrong pose.
- **Margins matter more than elegance.** Module 8's shortcut paths are shorter, but their long diagonals pass a few centimetres from shelf corners, and normal tracking error then becomes a collision. Following the A* cells on a map inflated by 0.4 m keeps a 0.2 m margin everywhere.
- **Safety is a separate layer, and it pays for itself.** Without the safety monitor the robot drives into the person and the pallet. With it, it stops, waits three seconds, marks the obstacle on its map and plans a way round. The planner alone could not do this, because neither obstacle is on the map.
- **Asking is a feature.** "Dock C" produces a question with the list of known places, and the robot does not move. Guessing would have delivered the red tote somewhere wrong.

## Stretch goals

- **Harder suite.** Add your own scenarios to a copy of `SCENARIOS`: two people, a pallet that appears mid-mission, a battery that only just suffices. Run `evaluate` over 10 seeds and report the success rate with its spread, not a single run.
- **Fewer markers.** Remove half the landmarks from `LANDMARKS`. How far apart can markers be before missions fail? Plot success rate against the number of markers.
- **Smooth paths.** Fit the A* corners with arcs or a spline, keeping the 0.2 m margin, and compare time and minimum clearance.
- **A language model as the parser.** Replace `parse_command` with an LLM call that returns the same JSON, using the agent pattern and guardrails from Project 14. Keep the rule-based parser as the fallback, and test both on 30 paraphrased commands.
- **A learned skill.** Train a policy with Project 16's methods to dock precisely at a shelf (the last 0.5 m), and compare it with the controller.
- **A real robot.** The structure (planner, localiser, controller, safety monitor, mission runner) maps directly onto ROS 2 nodes and Nav2. Port one piece to `rclpy` and run it in a simulator such as Gazebo.

## Portfolio angle

This is the project to show first. It is a complete autonomy stack written from scratch: a command interface that asks when unsure, task and path planning with a battery model, an EKF fusing odometry, gyro and landmarks, pure-pursuit control, a safety layer that stops, waits and replans, and an evaluation suite with ablations. Put the report and a short screen recording of the `rover` lab in your portfolio, and write two paragraphs on the trade-offs you found. A fair résumé line: "Built a complete warehouse-robot autonomy stack from scratch (language commands, A* planning, EKF localisation, pure-pursuit control, safety monitor). Passed all 80 evaluation runs (8 scenarios, 10 seeds) with no collisions, and showed with ablations that landmark localisation lifts the success rate from 25% to 100%."
