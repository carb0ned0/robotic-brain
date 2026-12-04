"""Simulated robot datasets for the machine learning projects (Modules 9 and 10).

Every generator is seeded, so the same call always returns the same data.
Each returns (X, y): X is a list of feature rows (lists of floats), y a list of labels.
"""
import math
import random

TERRAINS = {"tile": (0.20, 420.0), "carpet": (0.35, 690.0), "gravel": (0.95, 610.0)}


def terrain(n_per_class=80, seed=1):
    """Features [vibration RMS in m/s^2, motor current in mA]; labels 'tile', 'carpet', 'gravel'."""
    rng = random.Random(seed)
    X, y = [], []
    for name, (vib, cur) in TERRAINS.items():
        for _ in range(n_per_class):
            X.append([rng.gauss(vib, 0.12), rng.gauss(cur, 70.0)])
            y.append(name)
    order = list(range(len(X)))
    rng.shuffle(order)
    return [X[i] for i in order], [y[i] for i in order]


def fleet_log(n=400, seed=2):
    """Features [speed m/s, payload kg, slope %]; label: electrical power in watts.
    True model: 18 + 22 v + 0.9 m + 1.6 slope + 0.04 m * max(slope, 0), plus noise (sd 2.5 W).
    The last term (heavy loads going uphill) is one a linear model cannot capture exactly."""
    rng = random.Random(seed)
    X, y = [], []
    for _ in range(n):
        v, m, s = rng.uniform(0.2, 1.5), rng.uniform(0.0, 20.0), rng.uniform(-3.0, 6.0)
        X.append([v, m, s])
        y.append(18.0 + 22.0 * v + 0.9 * m + 1.6 * s + 0.04 * m * max(s, 0.0) + rng.gauss(0.0, 2.5))
    return X, y


def wet_floor(n=2000, wet_fraction=0.1, seed=3):
    """Features [slip (standardized), reflectance (standardized)]; label 1 = wet, 0 = dry."""
    rng = random.Random(seed)
    X, y = [], []
    for _ in range(n):
        wet = rng.random() < wet_fraction
        if wet:
            X.append([rng.gauss(1.4, 0.8), rng.gauss(1.0, 0.9)])
        else:
            X.append([rng.gauss(-0.15, 0.8), rng.gauss(-0.1, 0.9)])
        y.append(1 if wet else 0)
    return X, y


def ir_true_voltage(d):
    """The true response of the simulated infrared range sensor (volts at distance d metres)."""
    return 2.6 / (0.25 + d) + 0.15


def ir_sensor(n=60, noise=0.12, seed=4):
    """Features [distance m] between 0.1 and 1.5; label: measured voltage."""
    rng = random.Random(seed)
    X, y = [], []
    for _ in range(n):
        d = rng.uniform(0.1, 1.5)
        X.append([d])
        y.append(ir_true_voltage(d) + rng.gauss(0.0, noise))
    return X, y


def lidar_obstacles(n=600, beams=16, seed=5):
    """Module 10: a 16-beam forward lidar arc (ranges in metres, max 4); label 1 if an obstacle
    lies within 1.2 m in the robot's path (within 25 degrees of straight ahead), else 0."""
    rng = random.Random(seed)
    X, y = [], []
    for _ in range(n):
        ranges = [4.0] * beams
        if rng.random() < 0.5:                          # a side wall at some distance
            side = rng.choice((0, 1))
            dist = rng.uniform(0.4, 2.5)
            for k in range(beams):
                ang = math.radians(-60 + 120 * k / (beams - 1))
                along = dist / max(1e-6, abs(math.sin(ang))) if (ang < 0) == (side == 0) else 9.0
                ranges[k] = min(ranges[k], along)
        label = 0
        if rng.random() < 0.8:                          # an object somewhere in view
            centre = rng.uniform(-55, 55)
            width = rng.uniform(12, 30)                 # wider than the 8-degree beam spacing, so always seen
            dist = rng.uniform(0.3, 2.0)
            for k in range(beams):
                ang = -60 + 120 * k / (beams - 1)
                if abs(ang - centre) <= width / 2:
                    ranges[k] = min(ranges[k], dist)
            if dist < 1.2 and abs(centre) - width / 2 < 25:
                label = 1
        X.append([min(4.0, max(0.05, r + rng.gauss(0, 0.03))) for r in ranges])
        y.append(label)
    return X, y
