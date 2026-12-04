"""Project 5: feedback controllers and a path follower (Tasks 1 to 8).

Fill in each function or class. Delete the `raise NotImplementedError(...)` line
and write your code in its place. Check your work from the projects folder with:

    python3 check.py p05

Conventions: times in seconds, distances in metres, angles in radians.
error = setpoint - measurement. A pose is (x, y, theta). A path is a list of
(x, y) points joined by straight segments.
Each docstring says exactly what to do, with examples.
"""
import math


# ---------------------------------------------------------------- lesson 1: feedback and P control

class PController:
    """Task 1 (lesson 1). A proportional controller.

    PController(kp) stores the gain in self.kp.
    update(setpoint, measurement) returns kp * (setpoint - measurement).

    c = PController(2.0)
    c.update(1.0, 0.25)    -> 1.5
    c.update(1.0, 1.5)     -> -1.0    (past the target: push back)
    """

    def __init__(self, kp):
        raise NotImplementedError("Task 1: PController.__init__")

    def update(self, setpoint, measurement):
        raise NotImplementedError("Task 1: PController.update")


def step_metrics(times, values, setpoint, start=0.0):
    """Task 2 (lesson 1). Summarise a step response from `start` to `setpoint`.

    Return a dict with four keys. Work with the fraction of the step completed,
    f = (value - start) / (setpoint - start), so downward steps work too.
      "rise_time"           time when f first reaches 0.9 minus time when f first
                            reaches 0.1; None if it never reaches 0.9
      "overshoot"           100 * (largest f - 1), or 0.0 if f never exceeds 1
      "settling_time"       the first time after which every remaining value stays
                            within 2% of the step (|f - 1| <= 0.02); None if the last
                            value is outside that band
      "steady_state_error"  setpoint - values[-1]

    times = [0, 1, 2, 3, 4, 5], values = [0, 0.5, 0.95, 1.1, 1.01, 1.0], setpoint 1:
    rise_time 2 - 1 = 1 (f reaches 0.1 at t=1 and 0.9 at t=2), overshoot 10.0,
    settling_time 4 (from t=4 on, every value is within 0.02), steady_state_error 0.0.
    """
    raise NotImplementedError("Task 2: step_metrics")


# ---------------------------------------------------------------- lesson 2: PID

class PID:
    """Task 3 (lesson 2). A textbook PID controller with a fixed time step dt.

    PID(kp, ki, kd, dt) stores the four numbers (as self.kp, self.ki, self.kd,
    self.dt) and calls reset().
    reset() sets self.integral = 0.0 and forgets the previous error.
    update(setpoint, measurement):
        e = setpoint - measurement
        integral += e * dt
        derivative = (e - previous e) / dt, or 0.0 on the first call after reset
        return kp * e + ki * integral + kd * derivative

    pid = PID(2.0, 1.0, 0.5, 0.1)
    pid.update(1.0, 0.0)  -> 2*1 + 1*0.1 + 0      = 2.1
    pid.update(1.0, 0.2)  -> 2*0.8 + 1*0.18 + 0.5*(0.8-1)/0.1 = 0.78
    """

    def __init__(self, kp, ki, kd, dt):
        raise NotImplementedError("Task 3: PID.__init__")

    def reset(self):
        raise NotImplementedError("Task 3: PID.reset")

    def update(self, setpoint, measurement):
        raise NotImplementedError("Task 3: PID.update")


# ---------------------------------------------------------------- lesson 3: the real world

class RobustPID:
    """Task 4 (lesson 3). A PID that copes with saturation, setpoint jumps and noise.

    RobustPID(kp, ki, kd, dt, out_min=-inf, out_max=inf, d_alpha=0.0)
    Store everything under the same names (self.kp, ..., self.out_min, self.out_max,
    self.d_alpha) and call reset(). reset() sets self.integral = 0.0, self.d = 0.0,
    and forgets the previous measurement.

    update(setpoint, measurement):
      1. e = setpoint - measurement
      2. Derivative ON MEASUREMENT (no kick when the setpoint jumps):
            raw = -(measurement - previous measurement) / dt, or 0.0 on the first call
         then low-pass filter it: self.d = d_alpha * self.d + (1 - d_alpha) * raw
      3. u_raw = kp * e + ki * (self.integral + e * dt) + kd * self.d
      4. u = u_raw clipped into [out_min, out_max]
      5. Anti-windup: add e * dt to self.integral UNLESS the output was clipped
         (u != u_raw) and e has the same sign as u_raw (e * u_raw > 0), which
         would wind the integral further into saturation.
      6. return u

    pid = RobustPID(1.0, 1.0, 0.0, 0.1, out_min=-1, out_max=1)
    pid.update(5.0, 0.0)  -> 1    (u_raw = 5 + 0.5 is clipped; integral stays 0.0)
    """

    def __init__(self, kp, ki, kd, dt, out_min=-float("inf"), out_max=float("inf"), d_alpha=0.0):
        raise NotImplementedError("Task 4: RobustPID.__init__")

    def reset(self):
        raise NotImplementedError("Task 4: RobustPID.reset")

    def update(self, setpoint, measurement):
        raise NotImplementedError("Task 4: RobustPID.update")


def twiddle(cost, gains, deltas, tol=1e-3, max_rounds=1000):
    """Task 5 (lesson 3). Tune parameters by coordinate search ("twiddle").

    cost(gains) returns a number to minimise. Work on copies of `gains` and
    `deltas` (do not change the caller's lists). best = cost(gains). Then repeat
    rounds until sum(deltas) < tol or max_rounds rounds have run. In each round,
    for every index i:
      - add deltas[i] to gains[i]; if the cost improves, keep it and multiply
        deltas[i] by 1.1, then move on to the next i
      - otherwise try gains[i] - deltas[i] (2 * deltas[i] below the last try),
        but skip this try if it would make the gain negative; if the cost
        improves, keep it and multiply deltas[i] by 1.1
      - otherwise put gains[i] back where it was and multiply deltas[i] by 0.9
    Return (gains, best).

    twiddle(lambda g: (g[0] - 3) ** 2 + (g[1] - 1) ** 2, [0.0, 0.0], [1.0, 1.0])
        -> approximately ([3.0, 1.0], 0.0)
    """
    raise NotImplementedError("Task 5: twiddle")


# ---------------------------------------------------------------- lesson 4: following a path

def cross_track_error(path, x, y):
    """Task 6 (lesson 4). Signed distance from (x, y) to the nearest point of the path.

    For every segment (a, b), project the point onto it with the parameter
        s = clamp(((p - a) . (b - a)) / |b - a|^2, 0, 1)
    and measure the distance to a + s (b - a). Keep the nearest segment (the first
    one if two are equally near). The sign comes from the 2-D cross product
        (b - a) x (p - a) = dx * (y - ya) - dy * (x - xa)
    positive when the point is to the LEFT of the path's direction.
    Return (cte, i) where i is the index of the nearest segment.

    cross_track_error([(0, 0), (4, 0), (4, 3)], 2, 0.5)    -> (0.5, 0)
    cross_track_error([(0, 0), (4, 0), (4, 3)], 4.5, 1.5)  -> (-0.5, 1)
    """
    raise NotImplementedError("Task 6: cross_track_error")


def lookahead_point(path, x, y, lookahead, start=0):
    """Task 7 (lesson 4). The pure-pursuit carrot: where a circle around the robot meets the path.

    Search segments in order, from index `start`. For segment a -> b, solve
        |a + s (b - a) - (x, y)|^2 = lookahead^2
    a quadratic A s^2 + B s + C = 0 with d = b - a, f = a - (x, y):
        A = d.d,  B = 2 f.d,  C = f.f - lookahead^2
    Take only the LARGER root s = (-B + sqrt(B^2 - 4AC)) / (2A), the crossing
    furthest along the segment. If it exists and 0 <= s <= 1, return
    ((the point), segment index). Skip zero-length segments.
    If no segment has such a crossing, return (path[-1] as a tuple, len(path) - 2).

    path = [(0, 0), (4, 0), (4, 3)]
    lookahead_point(path, 1, 0, 1.0)     -> ((2.0, 0.0), 0)
    lookahead_point(path, 3.5, 0, 1.0)   -> ((4.0, 0.866...), 1)
    lookahead_point(path, 10, 10, 1.0)   -> ((4, 3), 1)    (nothing within reach)
    """
    raise NotImplementedError("Task 7: lookahead_point")


def pure_pursuit(pose, target, v):
    """Task 8 (lesson 4). Pure pursuit steering: return (v, omega).

    Transform the target into the robot frame (x ahead, y to the left):
        dx, dy = target - (x, y)
        x_R =  cos(theta) dx + sin(theta) dy
        y_R = -sin(theta) dx + cos(theta) dy
    The curvature of the arc to the target is 2 y_R / (x_R^2 + y_R^2), and
    omega = v * curvature. If the target is (almost) on the robot,
    x_R^2 + y_R^2 < 1e-12, return (v, 0.0).

    pure_pursuit((0, 0, 0), (1.0, 0.2), 0.5)          -> (0.5, 0.1923...)
    pure_pursuit((1, 1, math.pi / 2), (1, 2), 0.3)    -> (0.3, 0.0)   (straight ahead)
    """
    raise NotImplementedError("Task 8: pure_pursuit")
