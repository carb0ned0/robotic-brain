"""robolib.drive: a simulated differential-drive robot, plus reference versions of
the Project 3 functions so later projects never depend on your own Project 3.

Poses are tuples (x, y, theta) in metres, metres and radians. Headings are not
wrapped here, so they keep growing as a robot turns round and round; use
robolib.rmath.wrap_angle when you need the range (-pi, pi].
"""
import math
import random


def ticks_to_distance(ticks, ticks_per_rev, wheel_radius):
    """Distance rolled by a wheel (metres) for a number of encoder ticks."""
    return 2 * math.pi * wheel_radius * ticks / ticks_per_rev


def body_velocity(v_left, v_right, wheel_base):
    """Wheel speeds (m/s) to (v, omega): forward speed and turn rate."""
    return (v_left + v_right) / 2, (v_right - v_left) / wheel_base


def wheel_speeds(v, omega, wheel_base):
    """(v, omega) to the wheel speeds (v_left, v_right) that produce them."""
    return v - omega * wheel_base / 2, v + omega * wheel_base / 2


def step_pose(pose, v, omega, dt):
    """Move a pose for dt seconds at speed v and turn rate omega (midpoint heading)."""
    x, y, theta = pose
    mid = theta + omega * dt / 2
    return (x + v * math.cos(mid) * dt, y + v * math.sin(mid) * dt, theta + omega * dt)


class Odometry:
    """Dead reckoning from wheel encoder ticks (reference version of Project 3, Task 8)."""

    def __init__(self, wheel_radius, ticks_per_rev, wheel_base, pose=(0.0, 0.0, 0.0)):
        self.m_per_tick = 2 * math.pi * wheel_radius / ticks_per_rev
        self.wheel_base = wheel_base
        self.pose = tuple(float(v) for v in pose)
        self.distance = 0.0

    def update(self, ticks_left, ticks_right):
        """Add the ticks counted since the last update; return the new pose."""
        dl = ticks_left * self.m_per_tick
        dr = ticks_right * self.m_per_tick
        d = (dl + dr) / 2
        dtheta = (dr - dl) / self.wheel_base
        x, y, theta = self.pose
        mid = theta + dtheta / 2
        self.pose = (x + d * math.cos(mid), y + d * math.sin(mid), theta + dtheta)
        self.distance += abs(d)
        return self.pose


class DiffDriveSim:
    """A simulated two-wheeled robot on an open, flat floor, with realistic flaws.

    You command wheel speeds with step(); the robot moves its TRUE pose and
    reports only what its sensors measured: encoder ticks (the return value of
    step) and a gyro turn rate (gyro()). Robot code should estimate the pose
    from those, and use sim.pose only to check how well it did.

    wheel_radius, wheel_base, ticks_per_rev   what the robot's software believes
    left_scale, right_scale   each wheel's real size relative to the believed size
                              (1.01 means 1% bigger, so it rolls 1% further)
    slip                      random slip: each step, each wheel's ground distance is
                              multiplied by (1 + gauss(0, slip))
    gyro_bias, gyro_noise     gyro error in rad/s: a constant offset plus Gaussian noise
    max_wheel_speed           commands are clamped to +-this, in m/s
    seed                      fixes the random numbers, so runs repeat exactly
    """

    def __init__(self, pose=(0.0, 0.0, 0.0), wheel_radius=0.05, wheel_base=0.3, ticks_per_rev=360,
                 left_scale=1.0, right_scale=1.0, slip=0.0, gyro_bias=0.0, gyro_noise=0.0,
                 max_wheel_speed=1.0, seed=1):
        self.pose = tuple(float(v) for v in pose)
        self.wheel_radius = wheel_radius
        self.wheel_base = wheel_base
        self.ticks_per_rev = ticks_per_rev
        self.left_scale, self.right_scale = left_scale, right_scale
        self.slip = slip
        self.gyro_bias, self.gyro_noise = gyro_bias, gyro_noise
        self.max_wheel_speed = max_wheel_speed
        self.rng = random.Random(seed)
        self.time = 0.0
        self.distance = 0.0
        self._angle = [0.0, 0.0]
        self._count = [0, 0]
        self._gyro = 0.0

    def step(self, v_left, v_right, dt):
        """Drive for dt seconds with wheel speed commands in m/s.

        Returns (ticks_left, ticks_right): whole encoder ticks counted during
        this step (negative when a wheel turns backwards).
        """
        m = self.max_wheel_speed
        vl = max(-m, min(m, v_left))
        vr = max(-m, min(m, v_right))
        # the motors turn each wheel by the angle the software believes gives that speed
        turn_l = vl / self.wheel_radius * dt
        turn_r = vr / self.wheel_radius * dt
        self._angle[0] += turn_l
        self._angle[1] += turn_r
        # what the floor really sees: real wheel sizes and random slip
        dl = turn_l * self.wheel_radius * self.left_scale * (1 + self.rng.gauss(0, self.slip))
        dr = turn_r * self.wheel_radius * self.right_scale * (1 + self.rng.gauss(0, self.slip))
        d = (dl + dr) / 2
        dtheta = (dr - dl) / self.wheel_base
        x, y, theta = self.pose
        mid = theta + dtheta / 2
        self.pose = (x + d * math.cos(mid), y + d * math.sin(mid), theta + dtheta)
        self.distance += abs(d)
        self.time += dt
        self._gyro = dtheta / dt + self.gyro_bias + self.rng.gauss(0, self.gyro_noise)
        counts = [math.floor(a / (2 * math.pi) * self.ticks_per_rev) for a in self._angle]
        ticks = (counts[0] - self._count[0], counts[1] - self._count[1])
        self._count = counts
        return ticks

    def gyro(self):
        """The gyro's reading of the turn rate during the last step, in rad/s."""
        return self._gyro


def course_segments(laps, straight_a=3.0, straight_b=2.0, radius=0.5, speed=0.4):
    """A rounded-rectangle patrol route as (v, omega, seconds) segments, turning left."""
    quarter = (math.pi / 2) * radius / speed
    segs = []
    for _ in range(laps):
        for length in (straight_a, straight_b, straight_a, straight_b):
            segs.append((speed, 0.0, length / speed))
            segs.append((speed, speed / radius, quarter))
    return segs
