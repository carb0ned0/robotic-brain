"""Project 4: kinematics for a planar robot arm (Tasks 1 to 7).

Fill in each function. Delete the `raise NotImplementedError(...)` line and
write your code in its place. Check your work from the projects folder with:

    python3 check.py p04

Conventions: lengths in metres, angles in radians.
`lengths` is a list of link lengths, from the base outwards, e.g. [0.5, 0.3].
`thetas` is a list of joint angles of the same length. Joint 1 is measured from
the x-axis; every later joint is measured RELATIVE to the link before it, so
all zeros means the arm lies straight along the x-axis.
Each docstring says exactly what the function must do, with examples.
"""
import math


# ---------------------------------------------------------------- lesson 1: workspace

def workspace_radii(lengths):
    """Task 1 (lesson 1). The nearest and farthest distance from the base the hand can reach.

    Return (r_min, r_max) for a planar arm with revolute joints and no joint limits.
    r_max is the sum of the lengths (arm straight). r_min is how close the hand can
    fold back: the longest link minus the sum of all the others, or 0 if that is
    negative (the hand can then reach the base itself).

    workspace_radii([0.5, 0.3])        -> (0.2, 0.8)
    workspace_radii([0.4, 0.4])        -> (0.0, 0.8)
    workspace_radii([0.5, 0.3, 0.1])   -> (0.1, 0.9)
    workspace_radii([0.2, 0.6, 0.1])   -> (0.3, 0.9)   (the long middle link sets r_min)
    """
    total = sum(lengths)
    longest = max(lengths)
    return (max(0.0, longest - (total - longest)), total)


def is_reachable(x, y, lengths):
    """Task 1 (lesson 1). True if the point (x, y) lies inside the workspace ring.

    Use workspace_radii. Points exactly on the boundary count as reachable; allow a
    tiny tolerance of 1e-9 so rounding does not exclude them.

    is_reachable(0.6, 0.2, [0.5, 0.3])    -> True
    is_reachable(0.85, 0.0, [0.5, 0.3])   -> False  (too far)
    is_reachable(0.1, 0.1, [0.5, 0.3])    -> False  (inside the hole)
    is_reachable(0.8, 0.0, [0.5, 0.3])    -> True   (exactly at full stretch)
    """
    r_min, r_max = workspace_radii(lengths)
    r = math.hypot(x, y)
    return r_min - 1e-9 <= r <= r_max + 1e-9


# ---------------------------------------------------------------- lesson 2: forward kinematics

def forward(thetas, lengths):
    """Task 2 (lesson 2). Forward kinematics: return the hand pose (x, y, phi).

    Chain the links from the base: keep a running absolute angle (the sum of the
    joint angles so far) and add each link's vector (l cos angle, l sin angle).
    phi is the hand's absolute angle, the sum of all joint angles, wrapped into
    (-pi, pi] with atan2(sin, cos).
    You may use 3x3 homogeneous matrices instead; the answer is the same.

    forward([0, 0], [0.5, 0.3])                        -> (0.8, 0.0, 0.0)
    forward([math.pi/2, 0], [0.5, 0.3])                -> (0.0, 0.8, pi/2)  (approximately)
    forward([0, math.pi/2], [0.5, 0.3])                -> (0.5, 0.3, pi/2)
    forward([math.pi/2, -math.pi/2, -math.pi/2], [0.5, 0.3, 0.1]) -> (0.3, 0.4, -pi/2)
    """
    x = y = angle = 0.0
    for theta, length in zip(thetas, lengths):
        angle += theta
        x += length * math.cos(angle)
        y += length * math.sin(angle)
    return (x, y, math.atan2(math.sin(angle), math.cos(angle)))


def joint_positions(thetas, lengths):
    """Task 3 (lesson 2). The (x, y) position of every joint and of the hand.

    Return a list of len(lengths) + 1 tuples: the base (0.0, 0.0) first, then the
    end of each link in order. The last tuple is the hand.

    joint_positions([math.pi/2, -math.pi/2], [0.5, 0.3])  -> [(0, 0), (0, 0.5), (0.3, 0.5)]  (approximately)
    """
    x = y = angle = 0.0
    points = [(0.0, 0.0)]
    for theta, length in zip(thetas, lengths):
        angle += theta
        x += length * math.cos(angle)
        y += length * math.sin(angle)
        points.append((x, y))
    return points


def jacobian(thetas, lengths, h=1e-6):
    """Task 4 (lesson 2). The 2 x n position Jacobian, estimated numerically.

    Return a list of two rows, [[dx/dtheta_1, ..., dx/dtheta_n], [dy/dtheta_1, ..., dy/dtheta_n]].
    For each joint j, add h to thetas[j] only, run forward, and divide the change
    in x and in y by h (a forward difference). Do not change the caller's list.

    For thetas = [0, pi/2] and lengths [0.5, 0.3] the exact answer is
        [[-0.3, -0.3],
         [ 0.5,  0.0]]
    and your numerical one should agree to about 5 decimal places.
    """
    x0, y0, _ = forward(thetas, lengths)
    J = [[0.0] * len(thetas), [0.0] * len(thetas)]
    for j in range(len(thetas)):
        bumped = list(thetas)
        bumped[j] += h
        x1, y1, _ = forward(bumped, lengths)
        J[0][j] = (x1 - x0) / h
        J[1][j] = (y1 - y0) / h
    return J


# ---------------------------------------------------------------- lesson 3: inverse kinematics

def ik_analytic(x, y, l1, l2, elbow_up=False):
    """Task 5 (lesson 3). Exact inverse kinematics for a two-link arm.

    Return (theta1, theta2) that put the hand at (x, y), or None if (x, y) is out of reach.
        cos(theta2) = (x^2 + y^2 - l1^2 - l2^2) / (2 l1 l2)
    If that value is below -1 or above 1 by more than 1e-9, return None. Otherwise
    clamp it into [-1, 1] (rounding can push a reachable point a hair outside) and
    take theta2 = +acos(...) for elbow down, or -acos(...) when elbow_up is True. Then
        theta1 = atan2(y, x) - atan2(l2 sin(theta2), l1 + l2 cos(theta2))
    Return theta1 wrapped into (-pi, pi].

    ik_analytic(0.8, 0.0, 0.5, 0.3)    -> (0.0, 0.0)          (fully stretched)
    ik_analytic(0.5, 0.3, 0.5, 0.3)    -> (0.0, pi/2)         (elbow down)
    ik_analytic(0.9, 0.0, 0.5, 0.3)    -> None
    """
    c2 = (x * x + y * y - l1 * l1 - l2 * l2) / (2 * l1 * l2)
    if c2 < -1 - 1e-9 or c2 > 1 + 1e-9:
        return None
    c2 = max(-1.0, min(1.0, c2))
    t2 = math.acos(c2)
    if elbow_up:
        t2 = -t2
    t1 = math.atan2(y, x) - math.atan2(l2 * math.sin(t2), l1 + l2 * math.cos(t2))
    return (math.atan2(math.sin(t1), math.cos(t1)), t2)


def ik_numeric(target, thetas, lengths, damping=0.05, tol=1e-6, max_iter=200):
    """Task 6 (lesson 3). Numerical IK by damped least squares, for any number of links.

    Start from the joint angles `thetas` (do not change the caller's list) and repeat:
      1. e = target - hand position (a 2-vector), using forward
      2. if |e| < tol, stop: return (angles, True)
         if |e| > 0.1, scale e down to length 0.1 (clamping the error keeps every
         step small, so a faraway or unreachable target cannot make the arm thrash)
      3. J = jacobian(angles, lengths), a 2 x n matrix
      4. A = J J^T + damping^2 I, a 2 x 2 matrix; w = A^-1 e (write the 2x2 inverse out)
      5. angles += J^T w
    After max_iter steps without converging, return (angles, False). An unreachable
    target therefore returns False with the hand as close as it could get.
    Return the angles as a list.

    ik_numeric((0.62, 0.18), [0.0, 0.5], [0.5, 0.3])   -> ([-0.1833, 1.3119], True)   (approximately)
    ik_numeric((0.62, 0.18), [1.0, -1.0], [0.5, 0.3])  -> ([0.7484, -1.3119], True)   (the other solution)
    """
    q = list(thetas)
    for _ in range(max_iter):
        x, y, _phi = forward(q, lengths)
        ex, ey = target[0] - x, target[1] - y
        dist = math.hypot(ex, ey)
        if dist < tol:
            return q, True
        if dist > 0.1:
            ex, ey = ex * 0.1 / dist, ey * 0.1 / dist
        J = jacobian(q, lengths)
        a = sum(v * v for v in J[0]) + damping ** 2
        b = sum(u * v for u, v in zip(J[0], J[1]))
        d = sum(v * v for v in J[1]) + damping ** 2
        det = a * d - b * b
        w0 = (d * ex - b * ey) / det
        w1 = (-b * ex + a * ey) / det
        for j in range(len(q)):
            q[j] += J[0][j] * w0 + J[1][j] * w1
    return q, False


def trace(waypoints, thetas, lengths, step=0.01):
    """Task 7 (lesson 3). Joint angles that make the hand follow a path of waypoints.

    Walk the straight segments between consecutive waypoints in small pieces, so no
    piece is longer than `step` metres: a segment of length L is split into
    n = max(1, ceil(L / step)) equal pieces. Solve ik_numeric for every point,
    warm-starting each solve from the previous solution (the first from `thetas`).

    Return a list of joint-angle lists: one for the first waypoint, then one for
    the end of every piece. So waypoints [(0.6, 0.0), (0.6, 0.05)] with step 0.01
    give 1 + 5 = 6 configurations.
    """
    q = list(thetas)
    q, _ok = ik_numeric(waypoints[0], q, lengths)
    out = [list(q)]
    for (xa, ya), (xb, yb) in zip(waypoints, waypoints[1:]):
        n = max(1, int(math.ceil(math.hypot(xb - xa, yb - ya) / step - 1e-9)))
        for k in range(1, n + 1):
            s = k / n
            q, _ok = ik_numeric((xa + s * (xb - xa), ya + s * (yb - ya)), q, lengths)
            out.append(list(q))
    return out
