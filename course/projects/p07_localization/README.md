# Project 7: Localization and mapping

You will give a simulated lidar robot the three abilities behind every autonomous floor robot: finding where it is on a known map (Monte Carlo localization), building a map when it knows where it is (occupancy grids), and correcting its drift with a loop closure (pose-graph SLAM). Each task matches a lesson in Module 7.

**File you edit:** `localize.py` (Tasks 1–7).
**Files you can read but should not edit:** `tests/`, `solution/`, `demo.py`, and `../robolib/world.py`, which holds the grid map, the exact ray caster and the lidar simulator.

## How to work

1. From the `projects` folder, run `python3 check.py p07`. Every task fails at first. That is expected.
2. Read the next docstring, replace the `raise NotImplementedError(...)` line with your code, and run the check again. Add `-v` for details.
3. Try things in a Python prompt: `from robolib.world import demo_map, lidar_scan`, then `m = demo_map()`, `print("\n".join(m.to_strings()))` and `lidar_scan(m, (1.0, 1.5, 0.0), 8)`.
4. Stuck for more than 20 minutes? Re-read the lesson section, then peek at `solution/`.

## Tasks

| Task | Lesson | What you write |
|---|---|---|
| 1 | 1 | `sample_motion`: move one particle with motion noise |
| 2 | 1 | `beam_likelihood`: Gaussian plus uniform beam model |
| 3 | 1 | `effective_sample_size` and `low_variance_resample` |
| 4 | 1 | `ParticleFilter`: predict, weight with ray casting, resample, estimate |
| 5 | 2 | `bresenham`: the cells along a ray |
| 6 | 2 | `OccupancyGrid`: log-odds updates from lidar scans |
| 7 | 3 | `optimize_pose_graph`: Gauss–Seidel relaxation with loop closures |

## The demo

When all seven tasks pass, run:

```console
python3 p07_localization/demo.py --open
```

It takes a few seconds. The report in `p07_localization/out/localization_report.html` shows:

1. **Global localization.** 1,000 particles start over the whole 10 m × 5 m floor. Watch them collapse onto a few look-alike places after the first scan, then onto the robot within about eight steps.
2. **Mapping with known poses.** One lap of 60-beam scans builds an occupancy grid of the floor.
3. **SLAM in miniature.** The same scans pasted at drifting odometry poses smear every wall. Keyframes, loop closures and your optimiser pull the path back to within a few centimetres, and the rebuilt map is sharp again.

Add `--solution` to see the finished report.

## Stretch goals

- **The likelihood field.** Ray casting is the slow part of `update`. `robolib/world.py` has `distance_field` and `field_lookup`: project each beam's end point into the map and score it by its distance to the nearest wall. This is the default sensor model in ROS's AMCL. Measure the speed-up and compare the accuracy.
- **Kidnap the robot.** Halfway through the demo, teleport the true robot. Add random particle injection (replace 2% of particles each step with random free poses) and count the steps to recover.
- **Fewer particles.** Run the global localization with 100, 300 and 1,000 particles over 20 random seeds. Plot the success rate against the time per step.
- **Faster SLAM.** Gauss–Seidel needs about 2,000 sweeps here. Write a solver that builds the normal equations and solves them directly (one Gauss–Newton step is exact for this linear problem) and compare.
- **Frontier exploration.** Using your `OccupancyGrid`, list the free cells next to unknown cells, and drive the robot to the nearest frontier until none remain.

## Portfolio angle

Localization and mapping questions come up in nearly every mobile-robotics interview. Show the particle snapshots and the before-and-after SLAM maps, and be ready to explain particle deprivation, why the beam model needs a uniform part, and why a false loop closure is dangerous. A fair résumé line: "Implemented Monte Carlo localization with a ray-cast lidar model, log-odds occupancy mapping and pose-graph optimisation from scratch; global localization within 8 steps on a 10 m × 5 m map, and loop closure cut pose error from 1.3 m to 0.03 m."
