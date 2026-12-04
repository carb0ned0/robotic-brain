"""Plants and reference controllers for Module 5 and later projects.

DCMotor       a motor shaft with inertia, friction, a load and a voltage limit
PID           a reference PID with output limits, anti-windup and derivative on measurement
pure_pursuit  steering towards a lookahead point
lookahead_point, cross_track_error   path geometry helpers
winding_track a smooth, winding test path
"""
import math
import random


class DCMotor:
    """The angle of a DC motor's shaft, driven by a voltage.

        inertia * d(speed)/dt = torque_constant * voltage - friction * speed - load
        d(angle)/dt = speed

    The voltage is clipped to +-max_voltage, like a real motor driver. step()
    integrates in small sub-steps and returns the measured angle, with Gaussian
    noise of standard deviation `noise` radians. `load` (a torque) can be changed
    at any time, for example to simulate picking up a weight.
    """

    def __init__(self, inertia=0.01, friction=0.1, torque_constant=0.5, max_voltage=12.0,
                 load=0.0, noise=0.0, seed=0):
        self.inertia, self.friction, self.k = inertia, friction, torque_constant
        self.max_voltage, self.load, self.noise = max_voltage, load, noise
        self.angle = self.speed = self.time = self.applied = 0.0
        self._rng = random.Random(seed)

    def step(self, voltage, dt):
        v = max(-self.max_voltage, min(self.max_voltage, voltage))
        self.applied = v
        n = max(1, int(math.ceil(dt / 0.0005)))
        h = dt / n
        for _ in range(n):
            acc = (self.k * v - self.friction * self.speed - self.load) / self.inertia
            self.speed += acc * h
            self.angle += self.speed * h
        self.time += dt
        return self.measure()

    def measure(self):
        return self.angle + (self._rng.gauss(0.0, self.noise) if self.noise else 0.0)


class PID:
    """Reference PID: output limits, anti-windup by clamping, filtered derivative on measurement."""

    def __init__(self, kp, ki, kd, dt, out_min=-float("inf"), out_max=float("inf"), d_alpha=0.0):
        self.kp, self.ki, self.kd, self.dt = kp, ki, kd, dt
        self.out_min, self.out_max, self.d_alpha = out_min, out_max, d_alpha
        self.reset()

    def reset(self):
        self.integral = 0.0
        self.prev_measurement = None
        self.d = 0.0

    def update(self, setpoint, measurement):
        e = setpoint - measurement
        raw = 0.0 if self.prev_measurement is None else -(measurement - self.prev_measurement) / self.dt
        self.prev_measurement = measurement
        self.d = self.d_alpha * self.d + (1 - self.d_alpha) * raw
        u_raw = self.kp * e + self.ki * (self.integral + e * self.dt) + self.kd * self.d
        u = max(self.out_min, min(self.out_max, u_raw))
        if not (u != u_raw and e * u_raw > 0):
            self.integral += e * self.dt
        return u


def cross_track_error(path, x, y):
    """(signed distance to the polyline, segment index). Positive = left of the path."""
    best = (float("inf"), 0.0, 0)
    for i in range(len(path) - 1):
        (xa, ya), (xb, yb) = path[i], path[i + 1]
        dx, dy = xb - xa, yb - ya
        L2 = dx * dx + dy * dy
        s = 0.0 if L2 == 0 else max(0.0, min(1.0, ((x - xa) * dx + (y - ya) * dy) / L2))
        d = math.hypot(x - xa - s * dx, y - ya - s * dy)
        if d < best[0]:
            side = dx * (y - ya) - dy * (x - xa)
            best = (d, math.copysign(d, side) if side else 0.0, i)
    return best[1], best[2]


def lookahead_point(path, x, y, lookahead, start=0):
    """First point, searching segments from `start`, where a circle of radius `lookahead` around
    (x, y) crosses the path (the crossing furthest along that segment). Returns (point, index).
    If there is none, returns the last point of the path."""
    for i in range(start, len(path) - 1):
        (xa, ya), (xb, yb) = path[i], path[i + 1]
        dx, dy = xb - xa, yb - ya
        fx, fy = xa - x, ya - y
        a = dx * dx + dy * dy
        if a == 0:
            continue
        b = 2 * (fx * dx + fy * dy)
        c = fx * fx + fy * fy - lookahead * lookahead
        disc = b * b - 4 * a * c
        if disc < 0:
            continue
        s = (-b + math.sqrt(disc)) / (2 * a)
        if 0.0 <= s <= 1.0:
            return (xa + s * dx, ya + s * dy), i
    return tuple(path[-1]), len(path) - 2


def pure_pursuit(pose, target, v):
    """(v, omega) that steer along the arc through `target`."""
    x, y, th = pose
    dx, dy = target[0] - x, target[1] - y
    xr = math.cos(th) * dx + math.sin(th) * dy
    yr = -math.sin(th) * dx + math.cos(th) * dy
    L2 = xr * xr + yr * yr
    if L2 < 1e-12:
        return v, 0.0
    return v, v * 2.0 * yr / L2


def winding_track(spacing=0.05):
    """A winding test path about 23 m long: S-bends, a hairpin and a straight, as (x, y) points."""
    pts = []
    s = 0.0
    x, y, th = 0.0, 0.0, 0.0
    # (length, curvature) pieces
    pieces = [(2.0, 0.0), (2.4, 0.65), (2.4, -0.65), (1.5, 0.0), (2.6, 1.2), (1.0, 0.0),
              (3.0, -0.5), (2.0, 0.9), (3.0, 0.0), (2.0, -0.8)]
    pts.append((x, y))
    for length, kappa in pieces:
        n = max(1, int(round(length / spacing)))
        h = length / n
        for _ in range(n):
            th_mid = th + 0.5 * kappa * h
            x += h * math.cos(th_mid)
            y += h * math.sin(th_mid)
            th += kappa * h
            s += h
            pts.append((round(x, 6), round(y, 6)))
    return pts
