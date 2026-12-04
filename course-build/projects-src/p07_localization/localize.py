"""Project 7: localization and mapping with a lidar (Tasks 1 to 7).

Fill in each function, method or class. Delete the `raise NotImplementedError(...)`
line and write your code in its place. Check your work from the projects folder with:

    python3 check.py p07

Conventions: metres and radians; a pose is (x, y, theta). A lidar scan is a list of
(relative_angle, range) pairs, as produced by robolib.world.lidar_scan. Maps are
robolib.world.GridMap objects: grid.raycast(x, y, angle, max_range) gives the
range a perfect lidar would measure from (x, y), grid.occupied(x, y) says whether
a point is inside a wall, and grid.cell_of / grid.center_of convert between
metres and (col, row) cells. Row 0 is at the bottom.
"""
import math
import random
import sys
from pathlib import Path

for _up in Path(__file__).resolve().parents[1:3]:     # find the projects folder, which holds robolib
    if (_up / "robolib").is_dir() and str(_up) not in sys.path:
        sys.path.insert(0, str(_up))
from robolib.world import GridMap  # noqa: E402,F401


def wrap_angle(a):
    """Wrap an angle to [-pi, pi). Provided, not a task."""
    return (a + math.pi) % (2 * math.pi) - math.pi


def logodds(p):
    """ln(p / (1 - p)). Provided, not a task."""
    return math.log(p / (1 - p))


# ---------------------------------------------------------------- lesson 1: particle filters

def sample_motion(pose, d, dtheta, sigma_d, sigma_theta, rng=random):
    """Task 1 (lesson 1). Move one particle by an odometry step, with noise.

    The robot reports that it turned by dtheta and then drove d metres forward.
    Draw a noisy turn and a noisy distance:

        theta' = theta + dtheta + gauss(0, sigma_theta)
        d'     = d + gauss(0, sigma_d)

    then move d' along the NEW heading theta'. Return (x', y', wrap_angle(theta')).
    Use rng.gauss, drawing the turn noise first and then the distance noise.

    sample_motion((0, 0, 0), 1.0, math.pi / 2, 0, 0)  -> (0.0, 1.0, 1.5708)  (approximately)
    """
    x, y, th = pose
    th2 = th + dtheta + rng.gauss(0, sigma_theta)
    d2 = d + rng.gauss(0, sigma_d)
    return x + d2 * math.cos(th2), y + d2 * math.sin(th2), wrap_angle(th2)


def beam_likelihood(expected, measured, sigma, max_range, eps=0.05):
    """Task 2 (lesson 1). Likelihood of one lidar beam: a Gaussian plus a uniform part.

        (1 - eps) * N(measured; expected, sigma^2) + eps / max_range

    where N(z; mu, sigma^2) = exp(-0.5 * ((z - mu) / sigma)^2) / (sigma * sqrt(2 pi)).
    The uniform part means one strange beam can never make a pose impossible.

    beam_likelihood(2.0, 2.0, 0.5, 8.0)  -> 0.76449...
    beam_likelihood(2.0, 7.0, 0.5, 8.0)  -> 0.00625 (just the uniform part, about)
    """
    g = math.exp(-0.5 * ((measured - expected) / sigma) ** 2) / (sigma * math.sqrt(2 * math.pi))
    return (1 - eps) * g + eps / max_range


def effective_sample_size(weights):
    """Task 3 (lesson 1), part 1. N_eff = 1 / sum(w_i^2), with the weights normalised to sum 1
    first. Raise ValueError if the weights sum to 0.

    effective_sample_size([1, 1, 1, 1])              -> 4.0
    effective_sample_size([0.97, 0.01, 0.01, 0.01])  -> 1.0624...
    """
    total = float(sum(weights))
    if total <= 0:
        raise ValueError("weights sum to zero")
    return 1.0 / sum((w / total) ** 2 for w in weights)


def low_variance_resample(items, weights, rng=random):
    """Task 3 (lesson 1), part 2. Low-variance (systematic) resampling.

    Return a new list of len(items) items, drawn with probability proportional to
    `weights` (which need not sum to 1). Lay the weights end to end; with
    step = total / n, start a pointer at rng.uniform(0, step) and move it forward by
    step n times, each time taking the item whose stretch of the line it is in.
    Use exactly one random number. Raise ValueError if the weights sum to 0.

    low_variance_resample(["a", "b"], [0, 1])  -> ["b", "b"]
    low_variance_resample(["a", "b", "c", "d"], [1, 1, 1, 1])  -> ["a", "b", "c", "d"]
    """
    n, total = len(items), float(sum(weights))
    if total <= 0:
        raise ValueError("weights sum to zero")
    step = total / n
    pointer = rng.uniform(0, step)
    out, cumulative, i = [], weights[0], 0
    for _ in range(n):
        while pointer > cumulative and i < n - 1:
            i += 1
            cumulative += weights[i]
        out.append(items[i])
        pointer += step
    return out


class ParticleFilter:
    """Task 4 (lesson 1). Monte Carlo localization on a GridMap with a lidar.

    Attributes you must keep up to date:
        self.particles   list of (x, y, theta) tuples
        self.weights     list of floats, same length, summing to 1

    __init__(grid, n, rng, sigma, eps, max_range)
        Store the arguments. Spread n particles uniformly over the free space:
        each is (x, y) = grid.sample_free(rng) with theta = rng.uniform(-pi, pi).
        All weights 1/n.
    predict(d, dtheta, sigma_d, sigma_theta)
        Move every particle with sample_motion (Task 1), passing self.rng.
    update(scan)
        For each particle, the log-likelihood of the scan is the sum over beams of
        log(beam_likelihood(expected, measured, sigma, max_range, eps)), where
        expected = grid.raycast(x, y, theta + rel_angle, max_range). A particle inside
        a wall (grid.occupied(x, y)) gets weight 0. Multiply each old weight by
        exp(loglik - max_loglik) and normalise. If every weight is then 0, reset the
        weights to 1/n.
    resample()
        If effective_sample_size(self.weights) < n / 2, replace the particles using
        low_variance_resample with self.rng, set every weight to 1/n and return True.
        Otherwise change nothing and return False.
    estimate()
        Return (x, y, theta, spread): the weighted mean position, the weighted
        circular mean heading (atan2 of the weighted mean sin and cos), and the
        spread sqrt(sum w * ((x - mx)^2 + (y - my)^2)).
    """

    def __init__(self, grid, n=500, rng=random, sigma=0.3, eps=0.05, max_range=8.0):
        self.grid, self.n, self.rng = grid, n, rng
        self.sigma, self.eps, self.max_range = sigma, eps, max_range
        self.particles = []
        for _ in range(n):
            x, y = grid.sample_free(rng)
            self.particles.append((x, y, rng.uniform(-math.pi, math.pi)))
        self.weights = [1.0 / n] * n

    def predict(self, d, dtheta, sigma_d=0.05, sigma_theta=0.03):
        self.particles = [sample_motion(p, d, dtheta, sigma_d, sigma_theta, self.rng) for p in self.particles]

    def update(self, scan):
        logs = []
        for x, y, th in self.particles:
            if self.grid.occupied(x, y):
                logs.append(None)
                continue
            total = 0.0
            for a, z in scan:
                expected = self.grid.raycast(x, y, th + a, self.max_range)
                total += math.log(beam_likelihood(expected, z, self.sigma, self.max_range, self.eps))
            logs.append(total)
        valid = [v for v in logs if v is not None]
        if not valid:
            self.weights = [1.0 / self.n] * self.n
            return
        top = max(valid)
        new = [0.0 if v is None else w * math.exp(v - top) for w, v in zip(self.weights, logs)]
        s = sum(new)
        self.weights = [w / s for w in new] if s > 0 else [1.0 / self.n] * self.n

    def resample(self):
        if effective_sample_size(self.weights) >= self.n / 2:
            return False
        self.particles = low_variance_resample(self.particles, self.weights, self.rng)
        self.weights = [1.0 / self.n] * self.n
        return True

    def estimate(self):
        mx = sum(w * p[0] for w, p in zip(self.weights, self.particles))
        my = sum(w * p[1] for w, p in zip(self.weights, self.particles))
        s = sum(w * math.sin(p[2]) for w, p in zip(self.weights, self.particles))
        c = sum(w * math.cos(p[2]) for w, p in zip(self.weights, self.particles))
        spread = math.sqrt(sum(w * ((p[0] - mx) ** 2 + (p[1] - my) ** 2) for w, p in zip(self.weights, self.particles)))
        return mx, my, math.atan2(s, c), spread


# ---------------------------------------------------------------- lesson 2: occupancy grids

def bresenham(c0, r0, c1, r1):
    """Task 5 (lesson 2). The grid cells on the line from (c0, r0) to (c1, r1), both ends
    included, in order from the start, using Bresenham's integer algorithm. Works in
    every direction.

    bresenham(0, 0, 6, 2)  -> [(0, 0), (1, 0), (2, 1), (3, 1), (4, 1), (5, 2), (6, 2)]
    bresenham(2, 2, 2, 2)  -> [(2, 2)]
    """
    cells = []
    dc, dr = abs(c1 - c0), -abs(r1 - r0)
    sc, sr = (1 if c0 < c1 else -1), (1 if r0 < r1 else -1)
    err = dc + dr
    while True:
        cells.append((c0, r0))
        if (c0, r0) == (c1, r1):
            return cells
        e2 = 2 * err
        if e2 >= dr:
            err += dr
            c0 += sc
        if e2 <= dc:
            err += dc
            r0 += sr


class OccupancyGrid:
    """Task 6 (lesson 2). A log-odds occupancy grid map.

    Cell (col, row) covers the same area as in GridMap: x in [col*res, (col+1)*res),
    row 0 at the bottom. self.L[row][col] holds the log-odds, starting at 0.

    __init__(width, height, resolution, l_occ, l_free, clamp)
    cell_of(x, y)            -> (col, row), using floor
    probability(col, row)    -> 1 - 1 / (1 + exp(L))
    update_ray(x0, y0, x1, y1, hit)
        Walk the cells from cell_of(x0, y0) to cell_of(x1, y1) with bresenham. Add
        l_free to every cell except the last; add l_occ to the last cell if hit, and
        l_free if not. Clamp every updated value to [-clamp, clamp]. Skip cells
        outside the grid.
    update_scan(pose, scan, max_range)
        For each (rel_angle, r) beam: hit = r < max_range. The end point is at
        distance r along angle theta + rel_angle, except that a hit is pushed a
        further 1% of a cell (0.01 * res) along the beam so it lands inside the wall
        cell. Call update_ray from (x, y) to the end point.
    to_strings(occ=0.65, free=0.35)
        One string per row, TOP row first: '#' where probability > occ, '.' where
        it is < free, '?' otherwise.
    """

    def __init__(self, width, height, resolution=0.25, l_occ=logodds(0.7), l_free=logodds(0.4), clamp=4.0):
        self.width, self.height, self.res = width, height, float(resolution)
        self.l_occ, self.l_free, self.clamp = l_occ, l_free, clamp
        self.L = [[0.0] * width for _ in range(height)]

    def cell_of(self, x, y):
        return int(math.floor(x / self.res)), int(math.floor(y / self.res))

    def probability(self, col, row):
        return 1 - 1 / (1 + math.exp(self.L[row][col]))

    def _add(self, c, r, v):
        if 0 <= c < self.width and 0 <= r < self.height:
            self.L[r][c] = max(-self.clamp, min(self.clamp, self.L[r][c] + v))

    def update_ray(self, x0, y0, x1, y1, hit):
        cells = bresenham(*self.cell_of(x0, y0), *self.cell_of(x1, y1))
        for c, r in cells[:-1]:
            self._add(c, r, self.l_free)
        c, r = cells[-1]
        self._add(c, r, self.l_occ if hit else self.l_free)

    def update_scan(self, pose, scan, max_range):
        x, y, th = pose
        for a, r in scan:
            hit = r < max_range
            dist = r + (0.01 * self.res if hit else 0.0)
            self.update_ray(x, y, x + dist * math.cos(th + a), y + dist * math.sin(th + a), hit)

    def to_strings(self, occ=0.65, free=0.35):
        rows = []
        for r in range(self.height - 1, -1, -1):
            line = ""
            for c in range(self.width):
                p = self.probability(c, r)
                line += "#" if p > occ else "." if p < free else "?"
            rows.append(line)
        return rows


# ---------------------------------------------------------------- lesson 3: SLAM

def optimize_pose_graph(poses, edges, sweeps=200):
    """Task 7 (lesson 3). Gauss-Seidel relaxation of a translation-only pose graph.

    poses: list of (x, y) initial guesses (usually from odometry).
    edges: list of (i, j, dx, dy, w): a measurement that pose j - pose i = (dx, dy),
           with weight (stiffness) w > 0.

    Pose 0 is fixed. In each sweep, for k = 1, 2, ... in order, move pose k to the
    weighted average of where its edges say it should be: an edge (i, k, ...) says
    pose_i + (dx, dy); an edge (k, j, ...) says pose_j - (dx, dy). Use the poses as
    already updated in this sweep (that is what makes it Gauss-Seidel). A pose with
    no edges stays where it is. Return a new list of (x, y) tuples; do not change
    the input.
    """
    poses = [list(p) for p in poses]
    for _ in range(sweeps):
        for k in range(1, len(poses)):
            sx = sy = sw = 0.0
            for i, j, mx, my, w in edges:
                if j == k:
                    sx += w * (poses[i][0] + mx)
                    sy += w * (poses[i][1] + my)
                    sw += w
                elif i == k:
                    sx += w * (poses[j][0] - mx)
                    sy += w * (poses[j][1] - my)
                    sw += w
            if sw > 0:
                poses[k] = [sx / sw, sy / sw]
    return [tuple(p) for p in poses]
