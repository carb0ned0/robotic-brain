"""World for Project 16 (imitation learning and a mini-ROS).

The robot drives anticlockwise round a corridor loop: the space between an outer wall (a 10 m x 6 m room) and an
inner block (2..8 m by 2..4 m), so the corridor is 2 m wide all the way round. It moves at a constant 0.6 m/s
and chooses only its turn rate. It senses the walls with five range beams (left, front-left, front,
front-right, right), up to 4 m. Touching within 0.15 m of a wall counts as a crash.

The expert is a "privileged teacher": it knows the robot's true pose and steers along a lane (the corridor's
centre line, or a line 0.5 m to its left or right) with pure pursuit. The learner sees only the five ranges.

    pose = (x, y, theta)                     metres and radians, theta = 0 means facing +x
    scan(pose) -> [5 ranges]                 left first, right last
    step(pose, turn_rate, rng=None, motor_noise=0.0) -> new pose (one 0.1 s step)
    expert_action(pose, lane=0.0) -> turn rate
    wall_distance(pose), crashed(pose), lane_error(pose, lane)
    box(x0, y0, x1, y1) -> obstacle segments, used as scan(pose, extra=...) and crashed(pose, extra=...)
    start_pose(rng, spread)                  a random start on the bottom straight
"""
import math
import random

SPEED = 0.6            # m/s, constant forward speed
DT = 0.1               # s per step
MAX_TURN = 1.5         # rad/s
MAX_RANGE = 4.0        # m
CRASH_DISTANCE = 0.15  # m
BEAMS = [90, 45, 0, -45, -90]           # degrees relative to the heading: left ... right
BEAM_NAMES = ["left", "front-left", "front", "front-right", "right"]
OUTER = (0.0, 0.0, 10.0, 6.0)
INNER = (2.0, 2.0, 8.0, 4.0)
LANES = {"left": 0.5, "middle": 0.0, "right": -0.5}     # offset towards the inner block (the robot's left)


def _segments(r):
    x0, y0, x1, y1 = r
    return [((x0, y0), (x1, y0)), ((x1, y0), (x1, y1)), ((x1, y1), (x0, y1)), ((x0, y1), (x0, y0))]


WALLS = _segments(OUTER) + _segments(INNER)


def ray(x, y, angle, extra=()):
    """Distance from (x, y) along `angle` to the first wall (or extra segment), or MAX_RANGE."""
    dx, dy = math.cos(angle), math.sin(angle)
    best = MAX_RANGE
    for (ax, ay), (bx, by) in list(WALLS) + list(extra):
        ex, ey = bx - ax, by - ay
        den = dx * ey - dy * ex
        if abs(den) < 1e-12:
            continue
        t = ((ax - x) * ey - (ay - y) * ex) / den
        u = ((ax - x) * dy - (ay - y) * dx) / den
        if t > 0 and 0 <= u <= 1 and t < best:
            best = t
    return best


def scan(pose, rng=None, noise=0.0, extra=()):
    """The five range readings (left first). Optional Gaussian noise in metres; extra = obstacle segments."""
    x, y, th = pose
    out = []
    for b in BEAMS:
        r = ray(x, y, th + math.radians(b), extra)
        if rng is not None and noise:
            r = min(MAX_RANGE, max(0.0, r + rng.gauss(0, noise)))
        out.append(r)
    return out


def step(pose, turn_rate, rng=None, motor_noise=0.0, speed=SPEED):
    """One 0.1 s step. The turn rate is clipped to +-MAX_TURN; motor_noise (rad/s) is added if rng is given."""
    if rng is not None and motor_noise:
        turn_rate += rng.gauss(0, motor_noise)
    w = max(-MAX_TURN, min(MAX_TURN, turn_rate))
    x, y, th = pose
    return (x + speed * DT * math.cos(th), y + speed * DT * math.sin(th), th + w * DT)


def wall_distance(pose):
    x, y = pose[0], pose[1]
    dx, dy = max(INNER[0] - x, 0.0, x - INNER[2]), max(INNER[1] - y, 0.0, y - INNER[3])
    inner = math.hypot(dx, dy) if (dx or dy) else -min(x - INNER[0], INNER[2] - x, y - INNER[1], INNER[3] - y)
    return min(x - OUTER[0], OUTER[2] - x, y - OUTER[1], OUTER[3] - y, inner)


def segment_distance(pose, seg):
    (ax, ay), (bx, by) = seg
    vx, vy = bx - ax, by - ay
    l2 = vx * vx + vy * vy
    t = 0.0 if l2 == 0 else max(0.0, min(1.0, ((pose[0] - ax) * vx + (pose[1] - ay) * vy) / l2))
    return math.hypot(pose[0] - ax - t * vx, pose[1] - ay - t * vy)


def box(x0, y0, x1, y1):
    """The four sides of a rectangular obstacle, as segments for scan(..., extra=...) and crashed(..., extra=...)."""
    return _segments((x0, y0, x1, y1))


def crashed(pose, extra=()):
    return wall_distance(pose) < CRASH_DISTANCE or any(segment_distance(pose, s) < CRASH_DISTANCE for s in extra)


def _lane(offset):
    a, b, c, d = 1.0 + offset, 9.0 - offset, 1.0 + offset, 5.0 - offset
    pts = [(a, c), (b, c), (b, d), (a, d)]
    cum = [0.0]
    for i in range(4):
        cum.append(cum[-1] + math.dist(pts[i], pts[(i + 1) % 4]))
    return pts, cum


def _closest(x, y, offset):
    pts, cum = _lane(offset)
    best = None
    for i in range(4):
        p, q = pts[i], pts[(i + 1) % 4]
        vx, vy = q[0] - p[0], q[1] - p[1]
        l2 = vx * vx + vy * vy
        t = max(0.0, min(1.0, ((x - p[0]) * vx + (y - p[1]) * vy) / l2))
        d = math.hypot(x - p[0] - t * vx, y - p[1] - t * vy)
        if best is None or d < best[0]:
            best = (d, cum[i] + t * math.sqrt(l2))
    return best[0], best[1], pts, cum


def lane_error(pose, lane=0.0):
    """Distance (m) from the lane's line: 0 for the centre line, +0.5 left lane, -0.5 right lane."""
    return _closest(pose[0], pose[1], lane)[0]


def expert_action(pose, lane=0.0, lookahead=1.0, gain=2.5):
    """The teacher: pure pursuit towards a point `lookahead` metres further along the lane."""
    x, y, th = pose
    _, s, pts, cum = _closest(x, y, lane)
    s = (s + lookahead) % cum[-1]
    for i in range(4):
        if s <= cum[i + 1]:
            p, q = pts[i], pts[(i + 1) % 4]
            t = (s - cum[i]) / (cum[i + 1] - cum[i])
            tx, ty = p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])
            break
    err = math.atan2(ty - y, tx - x) - th
    err = (err + math.pi) % (2 * math.pi) - math.pi
    return max(-MAX_TURN, min(MAX_TURN, gain * err))


def start_pose(rng, spread=1.0):
    """A start on the bottom straight, facing along the corridor. spread=0 gives the exact centre line,
    spread=1 up to 0.3 m sideways and 0.2 rad of heading error."""
    return (rng.uniform(2.5, 7.5), 1.0 + spread * rng.uniform(-0.3, 0.3), spread * rng.uniform(-0.2, 0.2))


def solve_linear(A, b):
    """Solve A x = b for a small square system (Gaussian elimination with partial pivoting)."""
    n = len(b)
    M = [list(map(float, row)) + [float(v)] for row, v in zip(A, b)]
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(M[r][c]))
        M[c], M[piv] = M[piv], M[c]
        if abs(M[c][c]) < 1e-12:
            raise ValueError("singular matrix")
        for r in range(n):
            if r != c and M[r][c]:
                f = M[r][c] / M[c][c]
                for k in range(c, n + 1):
                    M[r][k] -= f * M[c][k]
    return [M[i][n] / M[i][i] for i in range(n)]

