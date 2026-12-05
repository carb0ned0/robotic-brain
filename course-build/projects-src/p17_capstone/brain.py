"""Project 17, the capstone: the Warehouse Rover's brain (Tasks 1 to 10).

Fill in each function or method. Delete the `raise NotImplementedError(...)` line and write
your code in its place. Check your work from the projects folder with:

    python3 check.py p17

Commands in, deliveries out. You connect everything from the course into one robot:

    "bring the blue bin to packing and the spare motor to dock B"
        -> understand the command                         Task 1   (language, Modules 12-14)
        -> plan paths on the warehouse map                Task 2   (A*, Module 8)
        -> order the jobs and check the battery           Task 3   (search and planning, Modules 8 and 14)
        -> know where you are: odometry + landmarks       Tasks 4-5 (estimation, Modules 6-7)
        -> follow the path                                Task 6   (control, Modules 3 and 5)
        -> stay safe: stop, wait, replan                  Task 7   (safety, Modules 8 and 14)
        -> drive one leg, then a whole mission            Tasks 8-9 (integration)
        -> measure it over a suite of scenarios           Task 10  (evaluation, Modules 13-15)

The world is robolib.rover: read its docstring first. The robot may use only what RoverWorld offers its
software (encoders, gyro, lidar, landmarks, actions), never world.pose. Reference versions of earlier
projects' algorithms come from robolib (astar, PoseEKF, pure_pursuit, ...).
Only the standard library is used.
"""
import itertools
import math
import re
import sys
from pathlib import Path

_root = next(p for p in Path(__file__).resolve().parents if (p / "robolib").is_dir())
if str(_root) not in sys.path:
    sys.path.append(str(_root))
from robolib.rover import (PLACES, ITEMS, LANDMARKS, DT, WHEEL_BASE, MAX_SPEED, BATTERY_PER_M,   # noqa: E402
                           planning_grid, cell_of, center_of, make_world, check_scenario)
from robolib.plan import astar                                                                   # noqa: E402
from robolib.estimate import PoseEKF, mat_mul, mat_add, mat_sub, mat_vec, mat_inv, transpose, identity, wrap_angle  # noqa: E402,F401
from robolib.control import lookahead_point, pure_pursuit                                       # noqa: E402
from robolib.drive import ticks_to_distance                                                     # noqa: E402

RESERVE = 20.0           # percent of battery that must be left at the end of a mission
GOAL_TOLERANCE = 0.12    # m
LOOKAHEAD = 0.4          # m
MAX_TURN = 1.5           # rad/s
TURN_IN_PLACE = 0.5      # rad: heading errors larger than this are fixed by turning on the spot first
STOP_DISTANCE = 0.4      # m: something this close in front means stop
SLOW_DISTANCE = 0.7      # m: this close means half speed
FRONT_CONE = math.radians(30)
REPLAN_AFTER = 3.0       # s blocked before the robot marks the obstacle and replans


class CommandError(Exception):
    """Raised by parse_command; the message is a question or hint for the operator."""


# ---------------------------------------------------------------- lesson 1: understanding and planning

FILLER = {"please", "the", "an", "robot", "rover", "now", "can", "you", "could"}
_PLACE_NAMES = {p.lower(): p for p in PLACES}
_ITEM_NAMES = {i.lower(): i for i in ITEMS}


def _place(text):
    if text in _PLACE_NAMES:
        return _PLACE_NAMES[text]
    raise CommandError("I don't know a place called '%s'. Known places: %s." % (text, ", ".join(PLACES)))


def _item(text):
    if text in _ITEM_NAMES:
        return _ITEM_NAMES[text]
    raise CommandError("I don't know an item called '%s'. Known items: %s." % (text, ", ".join(ITEMS)))


def parse_command(text):
    """Task 1 (lesson 1). Turn an operator's command into jobs. Return a list of GROUPS, each a list of jobs.

    Steps happen group by group, in order; jobs inside one group may be done in any order.
      1. Lower-case. Split into groups on the word "then" (re.split(r"\\bthen\\b", ...)).
      2. Split each group into parts on the word "and" and on commas (re.split(r"\\band\\b|,", ...)).
      3. In each part, replace anything that is not a-z, 0-9 or a space with a space, drop the FILLER words,
         and join the remaining words with single spaces. Skip parts that end up empty.
      4. Match each part (in this order):
           "charge" or "recharge", optionally after "go"         -> {"type": "charge"}
           (go|drive|return|head) to PLACE                       -> {"type": "goto", "place": PLACE}
           [bring|take|move|deliver|carry|fetch] ITEM [from PLACE] to PLACE
                                                                 -> {"type": "deliver", "item": ITEM,
                                                                     "from": PLACE or None, "to": PLACE}
         (the verb is optional, so "the spare motor to dock B" after an "and" works too)
      5. Names are matched case-insensitively and returned with their official spelling ("dock a" -> "dock A").
         Unknown place: raise CommandError("I don't know a place called 'NAME'. Known places: " + the
         PLACES names joined with ", " + "."). Unknown item: the same with "an item" / "Known items:" / ITEMS.
         A part that matches no pattern: raise CommandError("Sorry, I did not understand 'PART'. Try: bring
         the red tote to dock A.").
    Example: parse_command("Bring the red tote to dock A, then charge") ==
             [[{"type": "deliver", "item": "red tote", "from": None, "to": "dock A"}], [{"type": "charge"}]]
    """
    groups = []
    for group_text in re.split(r"\bthen\b", text.lower()):
        jobs = []
        for part in re.split(r"\band\b|,", group_text):
            words = [w for w in re.sub(r"[^a-z0-9 ]", " ", part).split() if w not in FILLER]
            part = " ".join(words)
            if not part:
                continue
            if re.fullmatch(r"(?:go )?(?:re)?charge", part):
                jobs.append({"type": "charge"})
                continue
            m = re.fullmatch(r"(?:go|drive|return|head) to (.+)", part)
            if m:
                jobs.append({"type": "goto", "place": _place(m.group(1))})
                continue
            m = re.fullmatch(r"(?:(?:bring|take|move|deliver|carry|fetch) )?(.+?)(?: from (.+?))? to (.+)", part)
            if m:
                jobs.append({"type": "deliver", "item": _item(m.group(1)),
                             "from": _place(m.group(2)) if m.group(2) else None, "to": _place(m.group(3))})
                continue
            raise CommandError("Sorry, I did not understand '%s'. Try: bring the red tote to dock A." % part)
        if jobs:
            groups.append(jobs)
    return groups


def nearest_free(grid, cell, max_radius=4):
    """The free cell nearest to `cell` (searching squares of growing radius), or None. Provided."""
    for rad in range(max_radius + 1):
        best = None
        for dc in range(-rad, rad + 1):
            for dr in range(-rad, rad + 1):
                c, r = cell[0] + dc, cell[1] + dr
                if 0 <= r < len(grid) and 0 <= c < len(grid[0]) and not grid[r][c]:
                    d = dc * dc + dr * dr
                    if best is None or d < best[0]:
                        best = (d, (c, r))
        if best:
            return best[1]
    return None


def straighten(cells):
    """Keep only the cells where a path of cells changes direction (plus both ends). Provided.

    Why not shortcut_path from Module 8? Its long diagonal jumps pass a few centimetres from shelf corners,
    and 0.1 m of tracking error then means a collision. Staying on the A* cells keeps the full margin."""
    out = list(cells[:1])
    for i in range(1, len(cells) - 1):
        a, b, c = out[-1], cells[i], cells[i + 1]
        if (b[0] - a[0]) * (c[1] - b[1]) != (b[1] - a[1]) * (c[0] - b[0]):
            out.append(b)
    if len(cells) > 1:
        out.append(cells[-1])
    return out


def path_length(points):
    """Total length of a polyline of (x, y) points. Provided."""
    return sum(math.dist(points[i], points[i + 1]) for i in range(len(points) - 1))


def plan_path(grid, start, goal):
    """Task 2 (lesson 1). A drivable path from start (x, y) to goal (x, y), in metres, or None.

    1. Convert both points to planning cells with cell_of; if a cell is blocked, use nearest_free(grid, cell)
       instead (the robot's estimate may sit just inside an inflated wall). If either is None, return None.
    2. Search with astar(grid, start_cell, goal_cell); return None if there is no path.
    3. Keep the corners with straighten(cells), and convert each kept cell to metres with center_of.
    4. Replace the first point with `start` and the last with `goal` exactly (as tuples), so the path begins
       where the robot is and ends exactly at the place. A path always has at least 2 points.
    Example: plan_path(planning_grid(), PLACES["shelf D1"], PLACES["shelf D2"]) == [(8.85, 2.2), (8.85, 6.0)]
    """
    cells = []
    for p in (start, goal):
        c = cell_of(*p)
        if grid[c[1]][c[0]] if 0 <= c[1] < len(grid) and 0 <= c[0] < len(grid[0]) else True:
            c = nearest_free(grid, c)
        if c is None:
            return None
        cells.append(c)
    path, _, _ = astar(grid, cells[0], cells[1])
    if path is None:
        return None
    pts = [center_of(c) for c in straighten(path)]
    if len(pts) < 2:
        pts = [pts[0], pts[0]]
    pts[0], pts[-1] = tuple(start), tuple(goal)
    return pts


def plan_mission(groups, start, items, battery, grid):
    """Task 3 (lesson 1). Turn job groups into an ordered list of legs. Return the list of legs.

    A leg is a dict {"to": place name, "action": "pick" | "place" | "charge" | None, "item": item or None}.
      - deliver -> two legs: {"to": job["from"] or items[job["item"]], "action": "pick", "item": ITEM} and
                             {"to": job["to"], "action": "place", "item": ITEM}
      - goto    -> {"to": place, "action": None, "item": None}
      - charge  -> {"to": "charger", "action": "charge", "item": None}
    Groups stay in order. Inside a group, try every ordering of its jobs (itertools.permutations, in the
    order it generates them) and keep the first one with the shortest total driving distance from where the
    robot will be (`start` for the first group, then the last leg's place). Distance between two places is
    path_length(plan_path(grid, PLACES[a], PLACES[b])); cache it in a dict, the same pair is asked often.
    Battery: if battery - BATTERY_PER_M * (total distance of all legs from start) < RESERVE, put a charge leg
    first ({"to": "charger", "action": "charge", "item": None}). Check once; do not re-plan after adding it.
    """
    cache = {}

    def dist(a, b):
        if a == b:
            return 0.0
        if (a, b) not in cache:
            cache[(a, b)] = path_length(plan_path(grid, PLACES[a], PLACES[b]))
        return cache[(a, b)]

    def legs_of(job):
        if job["type"] == "deliver":
            return [{"to": job["from"] or items[job["item"]], "action": "pick", "item": job["item"]},
                    {"to": job["to"], "action": "place", "item": job["item"]}]
        if job["type"] == "goto":
            return [{"to": job["place"], "action": None, "item": None}]
        return [{"to": "charger", "action": "charge", "item": None}]

    def length(legs, here):
        total = 0.0
        for leg in legs:
            total += dist(here, leg["to"])
            here = leg["to"]
        return total

    legs, here = [], start
    for group in groups:
        best = None
        for order in itertools.permutations(group):
            cand = [leg for job in order for leg in legs_of(job)]
            d = length(cand, here)
            if best is None or d < best[0] - 1e-9:
                best = (d, cand)
        legs += best[1]
        here = legs[-1]["to"]
    if battery - BATTERY_PER_M * length(legs, start) < RESERVE:
        legs = [{"to": "charger", "action": "charge", "item": None}] + legs
    return legs


class Localizer:
    """Tasks 4 and 5 (lessons 1 and 2). Where am I? An EKF fed by odometry and landmark sightings.

    self.ekf is a robolib.estimate.PoseEKF started at `pose` (it holds .x = [x, y, theta] and .P, 3 x 3).
    """

    def __init__(self, pose):
        self.ekf = PoseEKF(pose, P=[[0.01, 0, 0], [0, 0.01, 0], [0, 0, 0.003]])
        self.updates = 0
        self.rejected = 0

    @property
    def pose(self):
        return tuple(self.ekf.x)

    def predict(self, ticks, gyro, dt):
        """Task 4 (lesson 1). Dead reckoning: move the estimate by one step of odometry.

        d = the mean of the two wheels' distances, ticks_to_distance(t, 360, 0.05) for each of ticks (left, right)
        dtheta = gyro * dt          (the gyro measures turning better than the wheels, which slip)
        Then self.ekf.predict(d, dtheta, q_d, q_theta) with q_d = (0.03 * d) ** 2 + 1e-6 and
        q_theta = (0.02 * dt) ** 2 + (0.05 * dtheta) ** 2.
        """
        d = (ticks_to_distance(ticks[0], 360, 0.05) + ticks_to_distance(ticks[1], 360, 0.05)) / 2
        dtheta = gyro * dt
        self.ekf.predict(d, dtheta, (0.03 * d) ** 2 + 1e-6, (0.02 * dt) ** 2 + (0.05 * dtheta) ** 2)

    def update_landmark(self, lid, rng, bearing, r_range=0.05 ** 2, r_bearing=0.03 ** 2, gate=9.21):
        """Task 5 (lesson 2). Correct the estimate with a sighting of landmark `lid` at (rng, bearing).

        With (lx, ly) = LANDMARKS[lid] and the estimate (x, y, th):
          dx, dy = lx - x, ly - y;  q = dx^2 + dy^2;  expected = [sqrt(q), wrap_angle(atan2(dy, dx) - th)]
          innovation v = [rng - expected[0], wrap_angle(bearing - expected[1])]
          H = [[-dx/sqrt(q), -dy/sqrt(q), 0], [dy/q, -dx/q, -1]];  R = [[r_range, 0], [0, r_bearing]]
          S = H P H^T + R;  if v^T S^-1 v > gate: count it in self.rejected and return False (an outlier)
          K = P H^T S^-1;  x = x + K v (then wrap theta);  P = (I - K H) P
        Count accepted updates in self.updates and return True.
        """
        x, y, th = self.ekf.x
        lx, ly = LANDMARKS[lid]
        dx, dy = lx - x, ly - y
        q = dx * dx + dy * dy
        r = math.sqrt(q)
        v = [rng - r, wrap_angle(bearing - wrap_angle(math.atan2(dy, dx) - th))]
        H = [[-dx / r, -dy / r, 0.0], [dy / q, -dx / q, -1.0]]
        P = self.ekf.P
        S = mat_add(mat_mul(mat_mul(H, P), transpose(H)), [[r_range, 0.0], [0.0, r_bearing]])
        Si = mat_inv(S)
        if sum(v[i] * Si[i][j] * v[j] for i in range(2) for j in range(2)) > gate:
            self.rejected += 1
            return False
        K = mat_mul(mat_mul(P, transpose(H)), Si)
        dxv = mat_vec(K, v)
        self.ekf.x = [x + dxv[0], y + dxv[1], wrap_angle(th + dxv[2])]
        self.ekf.P = mat_mul(mat_sub(identity(3), mat_mul(K, H)), P)
        self.updates += 1
        return True


# ---------------------------------------------------------------- lesson 2: driving, safety, integration

class Controller:
    """Task 6 (lesson 2). Follow a path of (x, y) points with pure pursuit.

    __init__(path): keep self.path as a list of (x, y) tuples and set self.index = 0.

    follow(pose, speed_limit=MAX_SPEED) returns (v_left, v_right, done):
      1. If the distance from pose to the LAST point is below GOAL_TOLERANCE: return (0.0, 0.0, True).
      2. target, i = lookahead_point(self.path, x, y, LOOKAHEAD, start=self.index); then self.index = i
         (start the search where you left off, so the robot never goes back along the path).
      3. err = wrap_angle(atan2(target_y - y, target_x - x) - theta).
         If abs(err) > TURN_IN_PLACE: turn on the spot: v = 0, w = clamp(2 * err, -MAX_TURN, MAX_TURN).
         Otherwise: v = min(speed_limit, 0.6 * distance_to_last_point + 0.1) * max(0.3, cos(err)),
                    w = pure_pursuit(pose, target, v)[1], clamped to +-MAX_TURN.
      4. Wheel speeds: v_left = v - w * WHEEL_BASE / 2, v_right = v + w * WHEEL_BASE / 2. done is False.
    """

    def __init__(self, path):
        self.path = [tuple(p) for p in path]
        self.index = 0

    def follow(self, pose, speed_limit=MAX_SPEED):
        x, y, th = pose
        gx, gy = self.path[-1]
        to_goal = math.hypot(gx - x, gy - y)
        if to_goal < GOAL_TOLERANCE:
            return 0.0, 0.0, True
        target, self.index = lookahead_point(self.path, x, y, LOOKAHEAD, start=self.index)
        err = wrap_angle(math.atan2(target[1] - y, target[0] - x) - th)
        if abs(err) > TURN_IN_PLACE:
            v, w = 0.0, max(-MAX_TURN, min(MAX_TURN, 2 * err))
        else:
            v = min(speed_limit, 0.6 * to_goal + 0.1) * max(0.3, math.cos(err))
            w = max(-MAX_TURN, min(MAX_TURN, pure_pursuit(pose, target, v)[1]))
        return v - w * WHEEL_BASE / 2, v + w * WHEEL_BASE / 2, False


class SafetyMonitor:
    """Task 7 (lesson 2). Watch the lidar in front of the robot.

    __init__(): set self.blocked_time = 0.0 and self.stops = 0.

    check(scan, dt) -> "stop" | "slow" | "go". scan is a list of (relative angle, range). Look only at beams
    with abs(angle) <= FRONT_CONE: if the smallest such range is < STOP_DISTANCE return "stop", if it is
    < SLOW_DISTANCE return "slow", otherwise "go". Keep self.blocked_time: add dt every time the answer is
    "stop", reset it to 0.0 otherwise. Count every "stop" answer in self.stops.

    obstacle_cells(scan, pose) -> set of planning cells for every beam (any angle) whose range r is below 1.5 m:
    the cells (cell_of) of the beam's end point (x + r cos(theta + a), y + r sin(theta + a)) AND of the point
    0.2 m further along the beam (range r + 0.2). The lidar sees only an obstacle's front face; assuming it is
    at least 0.2 m deep keeps the new path from cutting close behind it.
    """

    def __init__(self):
        self.blocked_time = 0.0
        self.stops = 0

    def check(self, scan, dt):
        front = [r for a, r in scan if abs(a) <= FRONT_CONE + 1e-9]
        m = min(front) if front else float("inf")
        if m < STOP_DISTANCE:
            self.blocked_time += dt
            self.stops += 1
            return "stop"
        self.blocked_time = 0.0
        return "slow" if m < SLOW_DISTANCE else "go"

    def obstacle_cells(self, scan, pose):
        x, y, th = pose
        return {cell_of(x + d * math.cos(th + a), y + d * math.sin(th + a)) for a, r in scan if r < 1.5 for d in (r, r + 0.2)}


def drive_leg(world, loc, goal, blocked, max_time=150.0):
    """Task 8 (lesson 2). Drive from the current estimate to `goal` (x, y). Return a dict:
    {"reached": bool, "time": seconds taken, "replans": n, "stops": safety stops, "path": the first path}.

    blocked is a set of planning cells discovered as obstacles (shared by the whole mission; add to it).
      grid = planning_grid(blocked); path = plan_path(grid, loc.pose[:2], goal)  (None: return not reached)
      ctrl = Controller(path); safety = SafetyMonitor(); t0 = world.time
      loop while world.time - t0 < max_time:
        scan = world.lidar(); status = safety.check(scan, DT)
        if safety.blocked_time > REPLAN_AFTER:
            add safety.obstacle_cells(scan, loc.pose) to blocked, re-plan from loc.pose; if a path exists,
            replace ctrl with Controller(new path) and count a replan; else remove those cells again (the
            obstacle may move away) and keep waiting. Reset safety.blocked_time to 0 either way.
        vl, vr, done = ctrl.follow(loc.pose, MAX_SPEED / 2 if status == "slow" else MAX_SPEED)
        if done: return reached
        if status == "stop": remove the forward part: v = (vl + vr) / 2; vl, vr = vl - v, vr - v
        ticks = world.step(vl, vr); loc.predict(ticks, world.gyro(), DT)
        for lid, r, b in world.landmarks(): loc.update_landmark(lid, r, b)
      return not reached (timed out)
    """
    grid = planning_grid(blocked)
    path = plan_path(grid, loc.pose[:2], goal)
    result = {"reached": False, "time": 0.0, "replans": 0, "stops": 0, "path": path}
    if path is None:
        return result
    ctrl, safety, t0 = Controller(path), SafetyMonitor(), world.time
    while world.time - t0 < max_time:
        scan = world.lidar()
        status = safety.check(scan, DT)
        if safety.blocked_time > REPLAN_AFTER:
            new = safety.obstacle_cells(scan, loc.pose) - blocked
            blocked |= new
            p = plan_path(planning_grid(blocked), loc.pose[:2], goal)
            if p is not None:
                ctrl = Controller(p)
                result["replans"] += 1
            else:
                blocked -= new
            safety.blocked_time = 0.0
        vl, vr, done = ctrl.follow(loc.pose, MAX_SPEED / 2 if status == "slow" else MAX_SPEED)
        if done:
            result.update(reached=True, time=world.time - t0, stops=safety.stops)
            return result
        if status == "stop":
            v = (vl + vr) / 2
            vl, vr = vl - v, vr - v
        ticks = world.step(vl, vr)
        loc.predict(ticks, world.gyro(), DT)
        for lid, r, b in world.landmarks():
            loc.update_landmark(lid, r, b)
    result.update(time=world.time - t0, stops=safety.stops)
    return result


def run_mission(world, command, start="charger"):
    """Task 9 (lesson 2). Carry out a command from start to finish. Return a report dict:
    {"question": None or the CommandError message, "legs": [one dict per leg: the leg's "to", "action",
     "item", plus "reached", "ok" (did the action succeed; True for legs with no action), "message"],
     "time": world.time at the end, "distance": world.distance, "replans": total, "stops": total,
     "paths": [each leg's first path], "estimate": the final loc.pose}

      groups = parse_command(command); on CommandError return the report with "question" set and no legs
      loc = Localizer(PLACES[start] + (0.0,))      (the robot knows it starts at that place, facing +x)
      legs = plan_mission(groups, start, world.items, world.battery, planning_grid())
      blocked = set(); for each leg: r = drive_leg(world, loc, PLACES[leg["to"]], blocked); then
        "pick" -> world.pick(item), "place" -> world.place(item), "charge" -> world.charge(); record the
        (ok, message); if the leg was not reached or its action failed, stop the mission there.
    """
    report = {"question": None, "legs": [], "time": world.time, "distance": 0.0, "replans": 0, "stops": 0,
              "paths": [], "estimate": None}
    try:
        groups = parse_command(command)
    except CommandError as e:
        report["question"] = str(e)
        return report
    loc = Localizer(PLACES[start] + (0.0,))
    legs = plan_mission(groups, start, world.items, world.battery, planning_grid())
    blocked = set()
    for leg in legs:
        r = drive_leg(world, loc, PLACES[leg["to"]], blocked)
        report["paths"].append(r["path"])
        report["replans"] += r["replans"]
        report["stops"] += r["stops"]
        ok, msg = True, ""
        if not r["reached"]:
            ok, msg = False, "could not reach %s" % leg["to"]
        elif leg["action"] == "pick":
            ok, msg = world.pick(leg["item"])
        elif leg["action"] == "place":
            ok, msg = world.place(leg["item"])
        elif leg["action"] == "charge":
            ok, msg = world.charge()
        report["legs"].append(dict(leg, reached=r["reached"], ok=ok, message=msg))
        if not ok:
            break
    report.update(time=world.time, distance=world.distance, estimate=loc.pose)
    return report


def evaluate(scenarios, seed=1):
    """Task 10 (lesson 2). Run every scenario and score it. Return (rows, summary).

    For each scenario s: world = make_world(s, seed); report = run_mission(world, s["command"],
    s.get("start", "charger")); ok, reason = check_scenario(s, world, report["question"] is not None).
    rows: one dict per scenario: {"name", "ok", "reason", "time" (report time), "distance",
          "collisions" (world.collisions), "replans", "stops", "pose_error": distance between the final
          estimate and the true world.pose (0.0 if there is no estimate), "min_clearance": world.min_clearance}
    summary: {"success_rate": fraction ok, "collisions": total, "mean_pose_error": mean of pose_error over
              runs that have an estimate, "total_time": sum of time}
    """
    rows = []
    for s in scenarios:
        world = make_world(s, seed)
        report = run_mission(world, s["command"], s.get("start", "charger"))
        ok, reason = check_scenario(s, world, report["question"] is not None)
        est = report["estimate"]
        err = math.hypot(est[0] - world.pose[0], est[1] - world.pose[1]) if est else 0.0
        rows.append({"name": s["name"], "ok": ok, "reason": reason, "time": report["time"],
                     "distance": report["distance"], "collisions": world.collisions, "replans": report["replans"],
                     "stops": report["stops"], "pose_error": err, "min_clearance": world.min_clearance})
    with_est = [r["pose_error"] for r, s in zip(rows, scenarios) if not s.get("expect_question")]
    summary = {"success_rate": sum(r["ok"] for r in rows) / len(rows),
               "collisions": sum(r["collisions"] for r in rows),
               "mean_pose_error": sum(with_est) / len(with_est) if with_est else 0.0,
               "total_time": sum(r["time"] for r in rows)}
    return rows, summary
