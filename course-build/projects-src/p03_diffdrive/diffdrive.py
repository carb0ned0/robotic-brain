"""Project 3: a differential-drive robot, its sensors and its odometry (Tasks 1 to 8).

Fill in each function. Delete the `raise NotImplementedError(...)` line and
write your code in its place. Check your work from the projects folder with:

    python3 check.py p03

Conventions: distances in metres, times in seconds, angles in radians.
A pose is a tuple (x, y, theta). Headings are NOT wrapped in this project,
so theta keeps growing past pi as the robot turns round and round.
Each docstring says exactly what the function or class must do, with examples.
"""
import math


# ---------------------------------------------------------------- lesson 1: sensors and actuators

def ticks_to_distance(ticks, ticks_per_rev, wheel_radius):
    """Task 1 (lesson 1). How far a wheel rolled, in metres, for a number of encoder ticks.

    One revolution (ticks_per_rev ticks) rolls one circumference, 2 * pi * wheel_radius.
    Negative ticks mean the wheel turned backwards, so return a negative distance.

    ticks_to_distance(360, 360, 0.05)    -> 0.3141...  (one full turn of a 5 cm wheel)
    ticks_to_distance(90, 360, 0.05)     -> 0.0785...
    ticks_to_distance(-180, 360, 0.05)   -> -0.1570...
    """
    return 2 * math.pi * wheel_radius * ticks / ticks_per_rev


def ultrasonic_distance(echo_time_s, temp_c=20.0):
    """Task 2 (lesson 1). Distance to an obstacle from an ultrasonic echo time.

    The sound travels there AND back. The speed of sound in air is about
    331.3 + 0.606 * temp_c metres per second. Raise ValueError if echo_time_s
    is negative.

    ultrasonic_distance(0.01)                -> 1.7171  (343.42 m/s at 20 C)
    ultrasonic_distance(0.01, temp_c=0.0)    -> 1.6565
    ultrasonic_distance(-0.001)              -> raises ValueError
    """
    if echo_time_s < 0:
        raise ValueError("an echo time cannot be negative")
    speed = 331.3 + 0.606 * temp_c
    return speed * echo_time_s / 2


def motor_command(speed, max_speed):
    """Task 3 (lesson 1). Turn a wanted wheel speed into a PWM duty cycle from -1 to 1.

    duty = speed / max_speed, clamped into [-1, 1]. Raise ValueError if
    max_speed is not positive.

    motor_command(0.2, 0.8)      -> 0.25
    motor_command(0.9, 0.8)      -> 1.0     (saturated)
    motor_command(-1.4, 0.8)     -> -1.0
    motor_command(0.5, 0.0)      -> raises ValueError
    """
    if max_speed <= 0:
        raise ValueError("max_speed must be positive")
    return max(-1.0, min(1.0, speed / max_speed))


# ---------------------------------------------------------------- lesson 2: the control loop and time

def integrate_gyro(rates, dt, start=0.0):
    """Task 4 (lesson 2). Headings from a list of gyro turn-rate readings.

    rates   gyro readings in rad/s, one every dt seconds
    start   the heading before the first reading

    Use Euler integration: heading = heading + rate * dt for each reading.
    Return a list of len(rates) + 1 headings: the start, then the heading after
    each reading. Do not wrap the angles.

    integrate_gyro([0.1, 0.1, 0.1], 0.5)         -> [0.0, 0.05, 0.1, 0.15] (approximately)
    integrate_gyro([1.0, -1.0], 0.5, start=2.0)  -> [2.0, 2.5, 2.0]
    integrate_gyro([], 0.1, start=1.0)           -> [1.0]
    """
    headings = [start]
    for rate in rates:
        headings.append(headings[-1] + rate * dt)
    return headings


# ---------------------------------------------------------------- lesson 3: differential drive and odometry

def body_velocity(v_left, v_right, wheel_base):
    """Task 5 (lesson 3). Wheel speeds to body motion: return (v, omega).

    v = (v_right + v_left) / 2 and omega = (v_right - v_left) / wheel_base.

    body_velocity(0.5, 0.5, 0.3)     -> (0.5, 0.0)    straight ahead
    body_velocity(-0.3, 0.3, 0.3)    -> (0.0, 2.0)    spinning left on the spot
    body_velocity(0.4, 0.6, 0.3)     -> (0.5, 0.666...)
    """
    return (v_left + v_right) / 2, (v_right - v_left) / wheel_base


def wheel_speeds(v, omega, wheel_base):
    """Task 6 (lesson 3). Body motion to wheel speeds: return (v_left, v_right).

    v_left = v - omega * wheel_base / 2 and v_right = v + omega * wheel_base / 2.
    It undoes body_velocity.

    wheel_speeds(0.5, 0.0, 0.3)      -> (0.5, 0.5)
    wheel_speeds(0.0, 2.0, 0.3)      -> (-0.3, 0.3)
    """
    return v - omega * wheel_base / 2, v + omega * wheel_base / 2


def step_pose(pose, v, omega, dt):
    """Task 7 (lesson 3). Move a pose for dt seconds at speed v and turn rate omega.

    Use the midpoint heading, theta + omega * dt / 2, for the x and y update:
        x     += v * cos(mid) * dt
        y     += v * sin(mid) * dt
        theta += omega * dt
    Return the new pose as a tuple and do not wrap theta.

    step_pose((0, 0, 0), 1.0, 0.0, 0.5)      -> (0.5, 0.0, 0.0)
    step_pose((0, 0, 0), 0.0, 1.0, 0.5)      -> (0.0, 0.0, 0.5)    turning on the spot
    step_pose((0, 0, 0), 1.0, 1.0, 0.2)      -> (0.199..., 0.0199..., 0.2)
    """
    x, y, theta = pose
    mid = theta + omega * dt / 2
    return (x + v * math.cos(mid) * dt, y + v * math.sin(mid) * dt, theta + omega * dt)


class Odometry:
    """Task 8 (lesson 3). Dead reckoning: track a robot's pose from its wheel encoders.

    odo = Odometry(wheel_radius=0.05, ticks_per_rev=360, wheel_base=0.3)
    odo.update(20, 20)      # ticks counted by the left and right encoders since the last update
    odo.pose                -> the current estimate (x, y, theta), starting at (0.0, 0.0, 0.0)
    odo.distance            -> total distance the robot's centre has travelled (never negative)

    For each update: turn the ticks into wheel distances d_left and d_right, then
        d      = (d_left + d_right) / 2
        dtheta = (d_right - d_left) / wheel_base
    and move the pose by d along the midpoint heading theta + dtheta / 2.
    Add abs(d) to distance, so driving backwards still counts.
    """

    def __init__(self, wheel_radius, ticks_per_rev, wheel_base, pose=(0.0, 0.0, 0.0)):
        """Store the robot's dimensions, start at `pose` and set distance to 0.0."""
        self.wheel_radius = wheel_radius
        self.ticks_per_rev = ticks_per_rev
        self.wheel_base = wheel_base
        self.pose = tuple(float(v) for v in pose)
        self.distance = 0.0

    def update(self, ticks_left, ticks_right):
        """Add one encoder reading and return the new pose (also stored in self.pose)."""
        dl = ticks_to_distance(ticks_left, self.ticks_per_rev, self.wheel_radius)
        dr = ticks_to_distance(ticks_right, self.ticks_per_rev, self.wheel_radius)
        d = (dl + dr) / 2
        dtheta = (dr - dl) / self.wheel_base
        x, y, theta = self.pose
        mid = theta + dtheta / 2
        self.pose = (x + d * math.cos(mid), y + d * math.sin(mid), theta + dtheta)
        self.distance += abs(d)
        return self.pose
