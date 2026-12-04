# Project 2: robomath, your maths library

You will build `robomath.py`, a small library of the maths that every robot and every AI model runs on: vectors, angles, rotations, matrices, coordinate transforms, gradients, gradient descent, Gaussian noise and Bayes' rule. Every function is short, but together they can place a lidar scan on a map, train a model and reason about noisy sensors. Each task matches a lesson in Module 2, so do the tasks as you finish each lesson.

**File you edit:** `robomath.py` (Tasks 1–11).
**Files you can read but should not edit:** `tests/` (the checks), `solution/` (reference answers) and `demo.py`.

## How to work

1. Open a terminal in the `projects` folder and run `python3 check.py p02`. Every task fails at first. That is expected.
2. Read the docstring of the next function in `robomath.py`. It says exactly what to return, with examples, and which mistakes must raise `ValueError`.
3. Replace the `raise NotImplementedError(...)` line with your code, then run `python3 check.py p02` again. Add `-v` to see the details of a failure.
4. Try your functions at the `>>>` prompt as you go: `from robomath import *`, then `rotate((1, 0), math.pi / 2)`.
5. Stuck for more than 20 minutes? Re-read the lesson section first. The lessons show most of these functions; the tasks add the checks that make them safe to reuse.

## Tasks

| Task | Lesson | What you write |
|---|---|---|
| 1 | 1 | `add`, `sub`, `scale`: vector arithmetic for any length, refusing mismatched lengths |
| 2 | 1 | `dot`, `norm`, `normalize`, `distance` |
| 3 | 1 | `angle_between` (with the clamp) and `cosine_similarity` |
| 4 | 2 | `wrap_angle` into (−π, π] and `heading_to` with `atan2` |
| 5 | 2 | `rotate` a 2-D vector and `polar_to_xy` for lidar returns |
| 6 | 3 | `mat_vec`, `mat_mul`, `transpose` |
| 7 | 3 | `make_transform`, `apply_transform`, `invert_transform` (3×3 homogeneous transforms) |
| 8 | 4 | `derivative` and `gradient` by central differences |
| 9 | 4 | `gradient_descent`, returning every point it visits |
| 10 | 5 | `mean`, `variance` (population) and `gaussian_pdf` |
| 11 | 5 | `bayes_update`: prior times likelihood, normalized |

Why the fuss about `ValueError`? Silent wrong answers are the worst bugs in robotics. `zip` quietly drops the extra numbers when two vectors have different lengths, and a robot that computes with a truncated vector does something strange much later, far from the cause. Failing loudly, at the moment of the mistake, saves hours.

## The demo

After Task 7 the lidar part works; after Task 11 everything does. Run:

```console
python3 p02_robomath/demo.py --open
```

It writes `p02_robomath/out/robomath_report.html` with five charts:

- a simulated lidar scan of a room, placed on the map through your transform chain `T_world_robot · T_robot_lidar` (the points should sit on the walls)
- gradient descent paths on the lesson's bowl for three learning rates, and the loss at every step
- a histogram of 2,000 noisy range readings with the Gaussian from your `mean`, `variance` and `gaussian_pdf`
- a Bayes update in a corridor with three doors

Add `--solution` to see the finished report before you are done.

## Stretch goals

- Add `cross(a, b)` for 3-D vectors and check that the result is perpendicular to both inputs (its dot product with each is 0).
- Add `signed_angle(a, b)`, the angle from `a` to `b` in (−π, π], positive counterclockwise. Hint: `atan2` of the 2-D cross product and the dot product.
- Give `gradient_descent` a `tolerance` argument that stops early when the gradient's length falls below it, and count how many steps each learning rate needs.
- Add momentum to `gradient_descent` (the lesson's *Go deeper* box) and add a fourth path to the demo.
- Make `mat_mul` faster for big matrices by transposing `B` once, then time it on 100×100 matrices with `time.perf_counter()`.

## Portfolio angle

A from-scratch maths library with tests is a good way to show that you understand what NumPy and robotics libraries do underneath. In your README, show the lidar chart and explain the transform chain in two sentences. A fair résumé line: "Wrote and unit-tested a Python library for 2-D rigid transforms, numerical gradients and Bayesian updates, used to place lidar scans on a map."

From Project 3 onwards, the projects import the reference versions of these functions from `robolib/rmath.py`, so a small mistake here never blocks you later.
