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
        self.subs = {}
        self.last = {}
        self.counts = {}

    def subscribe(self, topic, callback):
        self.subs.setdefault(topic, []).append(callback)

    def publish(self, topic, msg):
        self.last[topic] = msg
        self.counts[topic] = self.counts.get(topic, 0) + 1
        for cb in list(self.subs.get(topic, [])):
            cb(msg)

    def topics(self):
        return sorted(set(self.subs) | set(self.counts))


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
        self.time = 0.0
        self._heap = []
        self._order = 0

    def add_timer(self, period, callback):
        heapq.heappush(self._heap, (self.time, self._order, period, callback))
        self._order += 1

    def spin(self, duration):
        end = self.time + duration
        while self._heap and self._heap[0][0] < end - 1e-9:
            t, order, period, cb = heapq.heappop(self._heap)
            self.time = t
            cb(t)
            heapq.heappush(self._heap, (t + period, order, period, cb))
        self.time = end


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
        self.bus, self.ex = bus, executor
        self.stop_distance, self.timeout = stop_distance, timeout
        self.stops = {"timeout": 0, "obstacle": 0}
        self.cmd, self.cmd_time, self.ranges = None, None, None
        bus.subscribe("/scan", self.on_scan)
        bus.subscribe("/cmd_vel_raw", self.on_cmd)
        executor.add_timer(period, self.tick)

    def on_scan(self, ranges):
        self.ranges = ranges

    def on_cmd(self, cmd):
        self.cmd, self.cmd_time = cmd, self.ex.time

    def tick(self, now):
        if self.cmd is None or now - self.cmd_time > self.timeout:
            self.stops["timeout"] += 1
            out = (0.0, 0.0)
        elif self.ranges is not None and min(self.ranges[1:4]) < self.stop_distance:
            self.stops["obstacle"] += 1
            out = (0.0, 0.0)
        else:
            out = self.cmd
        self.bus.publish("/cmd_vel", out)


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
