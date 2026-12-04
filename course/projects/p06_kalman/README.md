# Project 6: Kalman sensor fusion

You will build the estimators that let a robot know where it is despite noisy sensors and imperfect motion: noise statistics, a histogram (Bayes) filter, the one-dimensional Kalman filter, a general matrix Kalman filter, and an Extended Kalman Filter that fuses wheel odometry with GPS and rejects outliers. Each task matches a lesson in Module 6.

**File you edit:** `fusion.py` (Tasks 1–8).
**Files you can read but should not edit:** `tests/`, `solution/`, `demo.py`, and `../robolib/estimate.py`, which has the matrix helpers you'll use for Tasks 6–8.

## How to work

1. From the `projects` folder, run `python3 check.py p06`. Every task fails at first. That is expected.
2. Read the next docstring, replace the `raise NotImplementedError(...)` line with your code, and run the check again. Add `-v` for details.
3. For the matrix tasks, write down each matrix's shape before you multiply. Most bugs are shape bugs.
4. Stuck for more than 20 minutes? Re-read the lesson section, then peek at `solution/`.

## Tasks

| Task | Lesson | What you write |
|---|---|---|
| 1 | 1 | `mean_and_variance`: describe a sensor's noise |
| 2 | 1 | `gaussian_pdf`: the bell curve |
| 3 | 2 | `histogram_update`: Bayes' rule on a grid |
| 4 | 2 | `histogram_predict`: move and blur a grid belief |
| 5 | 3 | `kalman_predict_1d` and `kalman_update_1d` |
| 6 | 4 | `KalmanFilter`: the general matrix filter |
| 7 | 4 | `PoseEKF.predict`: odometry through a nonlinear motion model |
| 8 | 4 | `PoseEKF.update_gps`: GPS update with an outlier gate |

## The demo

When all eight tasks pass, run:

```console
python3 p06_kalman/demo.py --open
```

The report in `p06_kalman/out/fusion_report.html` has three parts:

1. **A lost robot in a corridor.** Your histogram filter's belief, step by step, as a heat map: watch the probability lock on to the true cell.
2. **Measuring the GPS.** A log taken while standing still gives the GPS noise (your `mean_and_variance`, checked against your `gaussian_pdf`). That variance becomes `r` for the filters, which is how it's done on real robots. Your 1-D filter averages the log.
3. **Two laps of a field.** A robot whose right wheel is 0.3% too big drives a 20 m × 10 m field. GPS fixes arrive once a second with 1.5 m noise, and about one in twelve is a 20 m multipath jump. Compare odometry, GPS, a constant-velocity `KalmanFilter` on GPS alone, and your `PoseEKF` with and without its outlier gate.

Add `--solution` to see the finished report.

## Stretch goals

- **Break it on purpose.** Set `q_th = 0.001 ** 2` in the demo. The EKF becomes overconfident about its heading, its gate starts rejecting good GPS fixes, and it never recovers. Explain why, and why that is one of the most dangerous failure modes in real systems.
- **Add a compass.** Write `update_heading(z_theta, r)` with H = [[0, 0, 1]], remembering to wrap the innovation. How much does the heading error shrink?
- **GPS dropouts.** Remove GPS between 60 s and 100 s (a tunnel). Plot the EKF's σ: it should grow during the outage and collapse when GPS returns.
- **Smooth the past.** Look up the Rauch–Tung–Striebel smoother and run it backwards over the logged EKF states. How much better is the path?

## Portfolio angle

"Fused odometry and GPS with an EKF" is a line that hiring managers for autonomy roles look for. Show the field chart and the error table, explain why gating matters, and mention how you chose `r` from data. A fair résumé line: "Implemented Bayes, Kalman and Extended Kalman filters from scratch; fused wheel odometry with GPS, with Mahalanobis outlier gating, reducing mean position error from 3.2 m (GPS) to 0.9 m."
