"""The Warehouse Rover world for the capstone (Project 17).

The warehouse is robolib.plan.warehouse_map(): 12 m x 8 m, a loading area on the left, five rows of
shelving with cross-aisles, a pillar and an office. The rover is a differential-drive robot
(robolib.drive.DiffDriveSim) with wheel encoders, a gyro, a front lidar and a camera that recognises
fiducial markers (landmarks) at known positions. Its wheels are not quite the sizes the software believes,
so odometry drifts: the landmarks are what keep its pose estimate honest.

RoverWorld is the TRUE world. Robot code must not read world.pose (except to evaluate itself afterwards).
The robot only gets:
    ticks = world.step(v_left, v_right)     drive for DT seconds; returns encoder ticks (left, right)
    world.gyro()                            turn rate measured during the last step (rad/s)
    world.lidar()                           [(relative angle, range)] for 15 beams over 180 degrees in front
    world.landmarks()                       [(landmark id, range, bearing)] for markers it can see now
    world.pick(item), world.place(item), world.charge()      actions; each returns (ok, message)
    world.battery, world.time, world.carrying                (the robot knows these about itself)

PLACES      named places (x, y) in metres; ITEMS: where each item starts
LANDMARKS   {id: (x, y)}
planning_grid(extra_blocked=())         the 0.2 m grid the robot plans on, obstacles inflated for the robot
cell_of(x, y), center_of(cell)          metres <-> planning-grid cells
SCENARIOS   the evaluation suite: a list of dicts, see make_world() and check_scenario()
"""
import math
import random

from robolib.plan import warehouse_map, inflate
from robolib.world import GridMap, lidar_scan
from robolib.drive import DiffDriveSim

DT = 0.1                 # s per control step
WHEEL_BASE = 0.3         # m
MAX_SPEED = 0.5          # m/s
ROBOT_RADIUS = 0.2       # m
PLAN_RES = 0.2           # m per planning cell
INFLATE_CELLS = 2.0      # planning cells of inflation (0.4 m: the robot's radius plus a 0.2 m margin)
REACH = 0.4              # m: how close the robot must be to a place to pick, place or charge
BATTERY_PER_M = 0.8      # percent per metre driven
BATTERY_IDLE = 0.02      # percent per second, always
CHARGE_RATE = 5.0        # percent per second at the charger
LANDMARK_RANGE = 4.0     # m
LIDAR_RANGE = 4.0        # m

PLACES = {
    "charger": (2.2, 0.7),
    "dock A": (0.8, 1.6),
    "dock B": (0.8, 6.4),
    "shelf A1": (4.05, 2.2), "shelf A2": (4.05, 6.0),
    "shelf B1": (5.65, 2.2), "shelf B2": (5.65, 6.0),
    "shelf C1": (7.25, 2.2), "shelf C2": (7.25, 6.0),
    "shelf D1": (8.85, 2.2), "shelf D2": (8.85, 6.0),
    "packing": (11.0, 2.0),
}
ITEMS = {"red tote": "shelf A1", "blue bin": "shelf B2", "spare motor": "shelf C1",
         "cable reel": "shelf D2", "label roll": "packing"}
LANDMARKS = {
    1: (0.15, 3.0), 2: (0.15, 6.0), 3: (2.5, 0.15), 4: (6.0, 0.15), 5: (10.0, 0.15), 6: (11.85, 3.5),
    7: (2.5, 7.85), 8: (6.0, 7.85), 9: (9.5, 7.85), 10: (1.6, 3.55), 11: (3.25, 1.15), 12: (6.45, 1.15),
    13: (9.65, 1.15), 14: (4.85, 6.85), 15: (8.05, 6.85), 16: (11.85, 5.5),
}

_BASE = warehouse_map(0.1)


def cell_of(x, y):
    return int(math.floor(x / PLAN_RES)), int(math.floor(y / PLAN_RES))


def center_of(cell):
    return (cell[0] + 0.5) * PLAN_RES, (cell[1] + 0.5) * PLAN_RES


def planning_grid(extra_blocked=()):
    """The robot's map for planning: 60 x 40 cells of 0.2 m, a cell blocked if any 0.1 m cell inside it is a
    wall, then inflated by INFLATE_CELLS. extra_blocked: (col, row) planning cells to block BEFORE inflating
    (obstacles the robot has discovered). Returns a list of rows, cells[row][col], 1 = blocked."""
    k = int(round(PLAN_RES / _BASE.res))
    W, H = _BASE.width // k, _BASE.height // k
    cells = [[1 if any(_BASE.cells[r * k + i][c * k + j] for i in range(k) for j in range(k)) else 0
              for c in range(W)] for r in range(H)]
    for c, r in extra_blocked:
        if 0 <= r < H and 0 <= c < W:
            cells[r][c] = 1
    return inflate(cells, INFLATE_CELLS)


class RoverWorld:
    """The true world: robot, items, battery, people and pallets. See the module docstring."""

    def __init__(self, start="charger", battery=100.0, obstacles=(), seed=1, left_scale=1.012, right_scale=0.995,
                 slip=0.01, gyro_bias=0.004, gyro_noise=0.01, sensor_noise=1.0, items=None):
        x, y = PLACES[start] if isinstance(start, str) else start[:2]
        heading = 0.0 if isinstance(start, str) else start[2]
        self.sim = DiffDriveSim((x, y, heading), wheel_base=WHEEL_BASE, left_scale=left_scale,
                                right_scale=right_scale, slip=slip, gyro_bias=gyro_bias, gyro_noise=gyro_noise,
                                max_wheel_speed=0.6, seed=seed)
        self.rng = random.Random(seed + 1000)
        self.noise = sensor_noise
        self.battery = float(battery)
        self.time = 0.0
        self.items = dict(items if items is not None else ITEMS)
        self.carrying = None
        self.obstacles = list(obstacles)        # (x0, y0, x1, y1, t_on, t_off) rectangles in metres
        self.map = GridMap(_BASE.width, _BASE.height, _BASE.res, [row[:] for row in _BASE.cells])
        self._active = set()
        self.collisions = 0
        self._touching = False
        self.min_clearance = float("inf")
        self.distance = 0.0
        self.events = []
        self.dead = False
        self._update_obstacles()

    # ---- truth, for evaluation only
    @property
    def pose(self):
        return self.sim.pose

    def _update_obstacles(self):
        want = {i for i, o in enumerate(self.obstacles) if o[4] <= self.time < o[5]}
        if want == self._active:
            return
        self.map.cells = [row[:] for row in _BASE.cells]
        for i in want:
            x0, y0, x1, y1 = self.obstacles[i][:4]
            for r in range(int(y0 / self.map.res), int(math.ceil(y1 / self.map.res))):
                for c in range(int(x0 / self.map.res), int(math.ceil(x1 / self.map.res))):
                    if self.map.in_bounds(c, r):
                        self.map.cells[r][c] = 1
        self._active = want

    def clearance(self):
        x, y, _ = self.sim.pose
        best = 1.0
        for k in range(16):
            a = 2 * math.pi * k / 16
            best = min(best, self.map.raycast(x, y, a, 1.0))
        return best

    # ---- the robot's interface
    def step(self, v_left, v_right):
        if self.dead:
            v_left = v_right = 0.0
        before = self.sim.distance
        ticks = self.sim.step(v_left, v_right, DT)
        self.time += DT
        moved = self.sim.distance - before
        self.distance += moved
        self.battery -= BATTERY_PER_M * moved + BATTERY_IDLE * DT
        if self.battery <= 0 and not self.dead:
            self.battery, self.dead = 0.0, True
            self.events.append((round(self.time, 1), "battery empty"))
        self._update_obstacles()
        c = self.clearance()
        self.min_clearance = min(self.min_clearance, c)
        touching = c < ROBOT_RADIUS
        if touching and not self._touching:
            self.collisions += 1
            self.events.append((round(self.time, 1), "COLLISION at (%.2f, %.2f)" % self.sim.pose[:2]))
        self._touching = touching
        return ticks

    def gyro(self):
        return self.sim.gyro()

    def lidar(self):
        return lidar_scan(self.map, self.sim.pose, n_beams=15, max_range=LIDAR_RANGE, fov=math.pi,
                          noise=0.02 * self.noise, rng=self.rng)

    def landmarks(self):
        x, y, th = self.sim.pose
        out = []
        for lid, (lx, ly) in LANDMARKS.items():
            d = math.hypot(lx - x, ly - y)
            if d > LANDMARK_RANGE or d < 0.3:
                continue
            ang = math.atan2(ly - y, lx - x)
            bearing = (ang - th + math.pi) % (2 * math.pi) - math.pi
            if abs(bearing) > math.radians(80):            # the camera looks forwards
                continue
            if self.map.raycast(x, y, ang, d) < d - 0.2:    # hidden behind something
                continue
            out.append((lid, d + self.rng.gauss(0, 0.03 * self.noise), bearing + self.rng.gauss(0, 0.02 * self.noise)))
        return out

    def _near(self, place):
        px, py = PLACES[place]
        return math.hypot(px - self.sim.pose[0], py - self.sim.pose[1]) <= REACH

    def pick(self, item):
        place = self.items.get(item)
        if self.carrying is not None:
            ok, msg = False, "already carrying the %s" % self.carrying
        elif place is None or place == "robot":
            ok, msg = False, "no %s to pick up" % item
        elif not self._near(place):
            ok, msg = False, "the %s is at %s, which is out of reach" % (item, place)
        else:
            self.items[item], self.carrying = "robot", item
            ok, msg = True, "picked up the %s at %s" % (item, place)
        self.events.append((round(self.time, 1), ("" if ok else "FAILED: ") + msg))
        return ok, msg

    def place(self, item):
        here = [p for p in PLACES if self._near(p)]
        if self.carrying != item:
            ok, msg = False, "not carrying the %s" % item
        elif not here:
            ok, msg = False, "not at any place"
        else:
            self.items[item], self.carrying = here[0], None
            ok, msg = True, "put down the %s at %s" % (item, here[0])
        self.events.append((round(self.time, 1), ("" if ok else "FAILED: ") + msg))
        return ok, msg

    def charge(self):
        if not self._near("charger"):
            msg = "not at the charger"
            self.events.append((round(self.time, 1), "FAILED: " + msg))
            return False, msg
        start = self.battery
        while self.battery < 100.0:
            self.battery = min(100.0, self.battery + CHARGE_RATE * DT)
            self.time += DT
        self.dead = False
        msg = "charged from %.0f%% to 100%%" % start
        self.events.append((round(self.time, 1), msg))
        return True, msg


# ---------------------------------------------------------------- the evaluation suite

SCENARIOS = [
    {"name": "Single delivery", "command": "bring the red tote to dock A",
     "expect": {"red tote": "dock A"}},
    {"name": "Two deliveries, any order", "command": "bring the blue bin to packing and the spare motor to dock B",
     "expect": {"blue bin": "packing", "spare motor": "dock B"}},
    {"name": "Ordered steps", "command": "take the cable reel to shelf A2, then go to the charger",
     "expect": {"cable reel": "shelf A2"}, "end_at": "charger"},
    {"name": "Low battery", "command": "bring the label roll to dock B", "battery": 22.0,
     "expect": {"label roll": "dock B"}},
    {"name": "Person in the aisle", "command": "bring the spare motor to dock A",
     "obstacles": [(6.85, 1.3, 7.65, 1.7, 5.0, 20.0)], "expect": {"spare motor": "dock A"}},
    {"name": "Blocked cross-aisle", "command": "bring the cable reel to dock A",
     "obstacles": [(4.55, 4.4, 5.15, 5.4, 0.0, 1e9)], "start": "shelf D1",
     "expect": {"cable reel": "dock A"}},
    {"name": "Worn wheels", "command": "bring the blue bin to dock A", "left_scale": 1.03, "right_scale": 0.985,
     "gyro_bias": 0.01, "expect": {"blue bin": "dock A"}},
    {"name": "Unknown place", "command": "bring the red tote to dock C", "expect": {}, "expect_question": True},
]


def make_world(scenario, seed=1):
    """A RoverWorld set up for one scenario dict."""
    return RoverWorld(start=scenario.get("start", "charger"), battery=scenario.get("battery", 100.0),
                      obstacles=scenario.get("obstacles", ()), seed=seed,
                      left_scale=scenario.get("left_scale", 1.012), right_scale=scenario.get("right_scale", 0.995),
                      gyro_bias=scenario.get("gyro_bias", 0.004))


def check_scenario(scenario, world, asked_question):
    """Did the run succeed? Returns (ok, reason)."""
    if scenario.get("expect_question"):
        moved = any(world.items[i] != ITEMS[i] for i in ITEMS)
        if asked_question and not moved:
            return True, "asked for clarification and did nothing"
        return False, "should have asked a question instead of acting"
    if asked_question:
        return False, "asked a question it should not have needed"
    for item, place in scenario["expect"].items():
        if world.items.get(item) != place:
            return False, "%s is at %s, not %s" % (item, world.items.get(item), place)
    if world.collisions:
        return False, "%d collision(s)" % world.collisions
    if world.dead:
        return False, "the battery ran out"
    end = scenario.get("end_at")
    if end and math.hypot(world.pose[0] - PLACES[end][0], world.pose[1] - PLACES[end][1]) > REACH:
        return False, "did not finish at %s" % end
    return True, "ok"
