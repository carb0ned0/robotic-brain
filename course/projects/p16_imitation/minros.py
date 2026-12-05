"""Project 16, part 2: a mini-ROS (Tasks 8 to 10).

Fill in each method. Delete the `raise NotImplementedError(...)` line and write your code in its place.
Check your work from the projects folder with:

    python3 check.py p16

Real robot software is split into small programs called nodes that talk by publishing messages on named
topics. ROS 2 is the standard framework for this. Here you build its core ideas in a few dozen lines:

- a Bus that delivers each published message to every subscriber of its topic        (like ROS topics)
- an Executor with a simulated clock that fires timers at fixed rates                 (like rclpy's executor)
- a SafetyGate node that sits between the policy and the motors and stops the robot when something is
  close in front, or when the policy has gone quiet                                    (like a twist mux + watchdog)

The simulator, policy and logger nodes are provided at the bottom, so the demo can run the robot from
Part 1 as a graph of nodes. Messages are plain dicts or tuples. Only the standard library is used.
"""
import heapq
import sys
from pathlib import Path

_root = next(p for p in Path(__file__).resolve().parents if (p / "robolib").is_dir())
if str(_root) not in sys.path:
    sys.path.append(str(_root))
from robolib.imitsim import SPEED, DT, scan, step, crashed   # noqa: E402


class Bus:
    """Task 8 (lesson 4). Topics: publish a message and every subscriber of that topic receives it.

    bus.subscribe(topic, callback)   remember the callback; one topic can have many subscribers
    bus.publish(topic, msg)          call every subscriber's callback(msg) for that topic, in the order they
                                     subscribed; also store msg in bus.last[topic] and add 1 to bus.counts[topic]
                                     (publishing to a topic with no subscribers is fine)
    bus.topics()                     a sorted list of every topic that has been subscribed to or published on
    """

    def __init__(self):
        raise NotImplementedError("Task 8: Bus.__init__")

    def subscribe(self, topic, callback):
        raise NotImplementedError("Task 8: Bus.subscribe")

    def publish(self, topic, msg):
        raise NotImplementedError("Task 8: Bus.publish")

    def topics(self):
        raise NotImplementedError("Task 8: Bus.topics")


class Executor:
    """Task 9 (lesson 4). A simulated clock that runs timers.

    ex.time                          the current simulated time in seconds (starts at 0.0)
    ex.add_timer(period, callback)   callback(now) will run at now = t0, t0 + period, t0 + 2 * period, ...
                                     where t0 is ex.time when the timer was added
    ex.spin(duration)                advance the clock by `duration`, running every timer firing whose time is
                                     strictly before ex.time + duration (allow 1e-9 for rounding), in time order;
                                     firings at the same time run in the order the timers were added. Set
                                     ex.time to each firing's time while its callback runs, and to the end time
                                     afterwards. Timers keep their schedule across several spin() calls.
    Hint: keep a heap of (next_time, order, period, callback) and use heapq.
    """

    def __init__(self):
        raise NotImplementedError("Task 9: Executor.__init__")

    def add_timer(self, period, callback):
        raise NotImplementedError("Task 9: Executor.add_timer")

    def spin(self, duration):
        raise NotImplementedError("Task 9: Executor.spin")


class SafetyGate:
    """Task 10 (lesson 4). Sits between the policy and the motors.

    It subscribes to "/scan" (a list of 5 ranges) and "/cmd_vel_raw" (a (speed, turn_rate) tuple from the
    policy), and every time tick(now) runs it publishes ONE command on "/cmd_vel":
      - (0.0, 0.0) if no raw command has arrived yet, or the last one arrived more than `timeout` seconds
        before now: count it in self.stops["timeout"]
      - otherwise (0.0, 0.0) if the smallest of the three FRONT ranges (indices 1, 2, 3) of the latest scan is
        below stop_distance: count it in self.stops["obstacle"]
      - otherwise the latest raw command, unchanged
    The time a raw command arrives is executor.time at that moment.
    __init__ also adds a timer: executor.add_timer(period, self.tick).
    """

    def __init__(self, bus, executor, stop_distance=0.4, timeout=0.5, period=0.1):
        raise NotImplementedError("Task 10: SafetyGate.__init__")

    def on_scan(self, ranges):
        raise NotImplementedError("Task 10: SafetyGate.on_scan")

    def on_cmd(self, cmd):
        raise NotImplementedError("Task 10: SafetyGate.on_cmd")

    def tick(self, now):
        raise NotImplementedError("Task 10: SafetyGate.tick")


# ---------------------------------------------------------------- provided nodes

class SimNode:
    """The robot and its world. Every DT seconds: apply the latest "/cmd_vel" (speed, turn rate), move,
    then publish "/scan" (ranges) and "/pose" (x, y, theta). Obstacles are extra wall segments."""

    def __init__(self, bus, executor, pose, obstacles=(), rng=None, motor_noise=0.0, cmd_topic="/cmd_vel"):
        self.bus, self.pose, self.obstacles = bus, pose, list(obstacles)
        self.rng, self.motor_noise, self.cmd = rng, motor_noise, (0.0, 0.0)
        self.crashed = False
        bus.subscribe(cmd_topic, self.on_cmd)
        executor.add_timer(DT, self.tick)

    def on_cmd(self, cmd):
        self.cmd = cmd

    def tick(self, now):
        if not self.crashed:
            v, w = self.cmd
            if v > 0:
                self.pose = step(self.pose, w, self.rng, self.motor_noise, speed=v)
            self.crashed = crashed(self.pose, self.obstacles)
        self.bus.publish("/scan", scan(self.pose, extra=self.obstacles))
        self.bus.publish("/pose", self.pose)


class PolicyNode:
    """Runs a policy (ranges -> turn rate) on every "/scan" and publishes (SPEED, turn rate) on `out_topic`.
    Call stop() to simulate the policy process hanging: it then publishes nothing."""

    def __init__(self, bus, policy, out_topic="/cmd_vel_raw"):
        self.bus, self.policy, self.out, self.alive = bus, policy, out_topic, True
        bus.subscribe("/scan", self.on_scan)

    def on_scan(self, ranges):
        if self.alive:
            self.bus.publish(self.out, (SPEED, self.policy(ranges)))

    def stop(self):
        self.alive = False


class Recorder:
    """Records (time, message) for a few topics, for plots."""

    def __init__(self, bus, executor, topics):
        self.ex, self.log = executor, {t: [] for t in topics}
        for t in topics:
            bus.subscribe(t, lambda msg, t=t: self.log[t].append((self.ex.time, msg)))
