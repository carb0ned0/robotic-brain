"""Project 6: estimating a robot's state from noisy sensors (Tasks 1 to 8).

Fill in each function or method. Delete the `raise NotImplementedError(...)` line
and write your code in its place. Check your work from the projects folder with:

    python3 check.py p06

Conventions: distances in metres, angles in radians, q and r are VARIANCES.
Matrices are lists of rows and vectors are plain lists. For Tasks 6 to 8, use the
helpers in robolib/estimate.py (imported below): mat_mul, mat_vec, transpose,
mat_add, mat_sub, mat_inv, identity, vec_add, vec_sub and wrap_angle.
"""
import math
import sys
from pathlib import Path

for _up in Path(__file__).resolve().parents[1:3]:     # find the projects folder, which holds robolib
    if (_up / "robolib").is_dir() and str(_up) not in sys.path:
        sys.path.insert(0, str(_up))
from robolib.estimate import (identity, mat_add, mat_inv, mat_mul, mat_sub, mat_vec,  # noqa: E402,F401
                              transpose, vec_add, vec_sub, wrap_angle)


# ---------------------------------------------------------------- lesson 1: noise

def mean_and_variance(values):
    """Task 1 (lesson 1). Return (mean, variance) of a list of numbers.

    Use the population variance: the average of (value - mean)^2, dividing by n.
    Raise ValueError for an empty list.

    mean_and_variance([2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0])  -> (5.0, 4.0)
    """
    raise NotImplementedError("Task 1: mean_and_variance")


def gaussian_pdf(x, mu, sigma):
    """Task 2 (lesson 1). The Gaussian probability density at x.

        exp(-0.5 * ((x - mu) / sigma)^2) / (sigma * sqrt(2 pi))

    gaussian_pdf(0, 0, 1)        -> 0.3989...
    gaussian_pdf(2.0, 2.0, 0.03) -> 13.298...
    """
    raise NotImplementedError("Task 2: gaussian_pdf")


# ---------------------------------------------------------------- lesson 2: the Bayes filter

def histogram_update(belief, likelihoods):
    """Task 3 (lesson 2). Bayes update of a histogram belief.

    Multiply each cell's probability by the likelihood of the reading in that cell,
    then normalise so the result sums to 1. Return a new list (do not change the
    inputs). If every product is 0, raise ValueError (the reading is impossible
    under the current belief).

    histogram_update([0.5, 0.5], [0.75, 0.25])         -> [0.75, 0.25]
    histogram_update([0.2, 0.3, 0.5], [1.0, 0.0, 1.0]) -> [0.2857..., 0.0, 0.7142...]
    """
    raise NotImplementedError("Task 3: histogram_update")


def histogram_predict(belief, kernel, wrap=True):
    """Task 4 (lesson 2). Bayes predict step: move a histogram belief with a motion model.

    kernel maps a move (in cells) to its probability, e.g. {0: 0.1, 1: 0.8, 2: 0.1}
    means "moved 1 cell 80% of the time, 0 or 2 cells 10% each". For every cell i
    and every (move, p) in the kernel, add belief[i] * p to cell i + move.
    With wrap=True the world is circular: cell i + move wraps round modulo len(belief).
    With wrap=False, a destination past either end is clamped to the first or last
    cell (the robot stops against the end wall). Return a new list.

    histogram_predict([0, 1, 0, 0], {1: 1.0})               -> [0, 0, 1, 0]
    histogram_predict([0, 0, 0, 1], {1: 0.8, 0: 0.2})       -> [0.8, 0, 0, 0.2]   (wraps)
    histogram_predict([0, 0, 0, 1], {1: 0.8, 0: 0.2}, wrap=False) -> [0, 0, 0, 1.0]
    """
    raise NotImplementedError("Task 4: histogram_predict")


# ---------------------------------------------------------------- lesson 3: 1-D Kalman filter

def kalman_predict_1d(mu, var, u, q):
    """Task 5 (lesson 3). Predict: move the mean by u and grow the variance by q.

    Return (mu + u, var + q).

    kalman_predict_1d(0.64, 0.2, 1.0, 0.1) -> (1.64, 0.3)
    """
    raise NotImplementedError("Task 5: kalman_predict_1d")


def kalman_update_1d(mu, var, z, r):
    """Task 5 (lesson 3). Update with a measurement z of variance r.

        K = var / (var + r);  mu += K (z - mu);  var *= (1 - K)
    Return (mu, var).

    kalman_update_1d(0.0, 1.0, 0.8, 0.25) -> (0.64, 0.2)
    """
    raise NotImplementedError("Task 5: kalman_update_1d")


# ---------------------------------------------------------------- lesson 4: matrices and fusion

class KalmanFilter:
    """A general linear Kalman filter. self.x is the state (a list), self.P its covariance."""

    def __init__(self, x, P):
        self.x = [float(v) for v in x]
        self.P = [[float(v) for v in row] for row in P]

    def predict(self, F, Q, B=None, u=None):
        """Task 6 (lesson 4). Predict step.

            x <- F x            (plus B u when both B and u are given)
            P <- F P F^T + Q
        Store the results in self.x (a list) and self.P.
        """
        raise NotImplementedError("Task 6: KalmanFilter.predict")

    def update(self, z, H, R):
        """Task 6 (lesson 4). Update step with measurement z (a list).

            y = z - H x                 (the innovation)
            S = H P H^T + R
            K = P H^T S^-1
            x <- x + K y
            P <- (I - K H) P
        Store the results in self.x and self.P, and return y.
        """
        raise NotImplementedError("Task 6: KalmanFilter.update")


class PoseEKF:
    """An Extended Kalman Filter for a robot on the floor: state x = [x, y, theta].

    Odometry drives the predict step; GPS readings of (x, y) drive the update.
    """

    def __init__(self, pose=(0.0, 0.0, 0.0), P=None):
        self.x = [float(v) for v in pose]
        self.P = P if P is not None else [[0.01, 0, 0], [0, 0.01, 0], [0, 0, 0.0025]]

    def predict(self, d, dtheta, q_d, q_theta):
        """Task 7 (lesson 4). Predict from odometry: the robot drove d metres and turned dtheta.

        q_d and q_theta are the variances of d and dtheta. With m = theta + dtheta / 2
        (the midpoint heading, as in Module 3):
            new state:  [x + d cos m,  y + d sin m,  wrap_angle(theta + dtheta)]
            F = [[1, 0, -d sin m],          (Jacobian with respect to the state)
                 [0, 1,  d cos m],
                 [0, 0,  1      ]]
            V = [[cos m, -0.5 d sin m],     (Jacobian with respect to (d, dtheta))
                 [sin m,  0.5 d cos m],
                 [0,      1          ]]
            M = [[q_d, 0], [0, q_theta]]
            P <- F P F^T + V M V^T
        Use the OLD theta in m, F and V. Store the results in self.x and self.P.
        """
        raise NotImplementedError("Task 7: PoseEKF.predict")

    def update_gps(self, zx, zy, r, gate=13.8):
        """Task 8 (lesson 4). Update with a GPS reading (zx, zy), each with variance r.

            H = [[1, 0, 0], [0, 1, 0]],  R = [[r, 0], [0, r]]
            y = [zx - x, zy - y],  S = H P H^T + R
        Outlier gate: if gate is not None and y^T S^-1 y > gate, ignore the reading
        and return False (13.8 rejects readings a correct sensor would give less
        than once in a thousand). Otherwise apply the update as in KalmanFilter.update,
        wrap theta with wrap_angle, and return True.
        """
        raise NotImplementedError("Task 8: PoseEKF.update_gps")
