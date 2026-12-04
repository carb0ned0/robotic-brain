"""robolib.rmath: reference maths helpers for the later projects.

These are the finished functions from Project 2 (robomath), so a later project
never depends on your own Project 2 being perfect, plus a few small extras at
the end. Vectors are tuples, matrices are lists of rows, angles are radians.
"""
import math


# ---------------------------------------------------------------- lesson 1: vectors

def add(a, b):
    """Task 1 (lesson 1). Add two vectors of the same length, element by element.

    add((1, 2), (10, 20))        -> (11, 22)
    add((1, 2, 3), (1, 1, 1))    -> (2, 3, 4)
    add((1, 2), (1, 2, 3))       -> raises ValueError

    Raise ValueError if the lengths differ. zip() quietly stops at the shorter
    vector, so without the check the mistake would go unnoticed.
    """
    if len(a) != len(b):
        raise ValueError("vectors have different lengths: %d and %d" % (len(a), len(b)))
    return tuple(x + y for x, y in zip(a, b))


def sub(a, b):
    """Task 1 (lesson 1). Subtract vector b from vector a: the arrow from b to a.

    sub((5, 7), (2, 3))          -> (3, 4)
    sub((1, 2), (1, 2, 3))       -> raises ValueError
    """
    if len(a) != len(b):
        raise ValueError("vectors have different lengths: %d and %d" % (len(a), len(b)))
    return tuple(x - y for x, y in zip(a, b))


def scale(v, k):
    """Task 1 (lesson 1). Multiply every element of v by the number k.

    scale((1, -2), 3)            -> (3, -6)
    scale((0.5, 0.5, 1.0), 2)    -> (1.0, 1.0, 2.0)
    """
    return tuple(x * k for x in v)


def dot(a, b):
    """Task 2 (lesson 1). The dot product: multiply matching elements and add them up.

    dot((1, 2, 3), (4, 5, 6))    -> 32
    dot((1, 0), (0, 1))          -> 0      (perpendicular)
    dot((1, 2), (1, 2, 3))       -> raises ValueError
    """
    if len(a) != len(b):
        raise ValueError("vectors have different lengths: %d and %d" % (len(a), len(b)))
    return sum(x * y for x, y in zip(a, b))


def norm(v):
    """Task 2 (lesson 1). The length of v: the square root of the sum of squares.

    norm((3, 4))                 -> 5.0
    norm((1, 2, 2))              -> 3.0
    """
    return math.sqrt(sum(x * x for x in v))


def normalize(v):
    """Task 2 (lesson 1). The unit vector pointing the same way as v (length 1).

    normalize((3, 4))            -> (0.6, 0.8)
    normalize((0, 0))            -> raises ValueError (a zero vector has no direction)
    """
    n = norm(v)
    if n == 0:
        raise ValueError("cannot normalize a zero vector")
    return tuple(x / n for x in v)


def distance(a, b):
    """Task 2 (lesson 1). The straight-line distance between points a and b.

    distance((1, 1), (4, 5))     -> 5.0
    distance((1, 2), (1, 2, 3))  -> raises ValueError
    """
    return norm(sub(a, b))


def angle_between(a, b):
    """Task 3 (lesson 1). The angle between two vectors, in radians, from 0 to pi.

    angle_between((1, 0), (0, 1))    -> 1.5707... (pi / 2, 90 degrees)
    angle_between((1, 0), (-1, 0))   -> 3.1415... (pi)
    angle_between((3, 4), (6, 8))    -> 0.0
    angle_between((0, 0), (1, 0))    -> raises ValueError

    Clamp the cosine into [-1, 1] before math.acos: rounding can push it to
    1.0000000000000002, and math.acos would then crash.
    """
    na, nb = norm(a), norm(b)
    if na == 0 or nb == 0:
        raise ValueError("the angle with a zero vector is undefined")
    c = dot(a, b) / (na * nb)
    return math.acos(max(-1.0, min(1.0, c)))


def cosine_similarity(a, b):
    """Task 3 (lesson 1). Cosine of the angle between a and b, from -1 to 1.

    cosine_similarity((1, 2), (2, 4))    -> 1.0   (same direction)
    cosine_similarity((1, 0), (0, 1))    -> 0.0   (unrelated)
    cosine_similarity((1, 0), (-1, 0))   -> -1.0  (opposite)
    cosine_similarity((0, 0), (1, 0))    -> raises ValueError
    """
    na, nb = norm(a), norm(b)
    if na == 0 or nb == 0:
        raise ValueError("cosine similarity with a zero vector is undefined")
    return dot(a, b) / (na * nb)


# ---------------------------------------------------------------- lesson 2: angles

def wrap_angle(a):
    """Task 4 (lesson 2). Wrap any angle (radians) into the range (-pi, pi].

    wrap_angle(math.radians(190))    -> math.radians(-170)
    wrap_angle(math.radians(540))    -> math.pi
    wrap_angle(-math.pi)             -> math.pi    (-180 and 180 degrees are the same; return pi)
    wrap_angle(0.0)                  -> 0.0
    """
    a = math.fmod(a + math.pi, 2 * math.pi)
    if a <= 0:
        a += 2 * math.pi
    return a - math.pi


def heading_to(start, target):
    """Task 4 (lesson 2). The direction (radians) of the arrow from start to target.

    heading_to((0, 0), (1, 1))       -> 0.785... (pi / 4)
    heading_to((0, 0), (-3, 0))      -> 3.1415... (pi)
    heading_to((2, 2), (2, 0))       -> -1.5707... (-pi / 2)

    Use math.atan2, which takes y first.
    """
    return math.atan2(target[1] - start[1], target[0] - start[0])


def rotate(v, theta):
    """Task 5 (lesson 2). Rotate the 2-D vector v counterclockwise by theta radians.

    rotate((1, 0), math.pi / 2)              -> (0.0, 1.0)   (tiny rounding errors are fine)
    rotate((2, 1), math.radians(30))         -> (1.232..., 1.866...)
    """
    c, s = math.cos(theta), math.sin(theta)
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c)


def polar_to_xy(distance, bearing):
    """Task 5 (lesson 2). Turn a lidar return into a point in the sensor's frame.

    distance  how far away the return is (metres)
    bearing   its direction in radians: 0 is straight ahead (+x), positive is to the left

    polar_to_xy(2.0, 0.0)                    -> (2.0, 0.0)
    polar_to_xy(2.0, math.pi / 2)            -> (0.0, 2.0)   (tiny rounding errors are fine)
    polar_to_xy(1.0, math.radians(30))       -> (0.866..., 0.5)
    """
    return (distance * math.cos(bearing), distance * math.sin(bearing))


# ---------------------------------------------------------------- lesson 3: matrices and frames

def mat_vec(A, v):
    """Task 6 (lesson 3). Multiply matrix A by vector v. Returns a tuple.

    mat_vec([[2, 0], [0, 3]], (1, 1))        -> (2, 3)
    mat_vec([[0, -1], [1, 0]], (1, 0))       -> (0, 1)
    mat_vec([[1, 2, 3]], (1, 1))             -> raises ValueError (row length must equal len(v))
    """
    out = []
    for row in A:
        if len(row) != len(v):
            raise ValueError("matrix row has %d entries but the vector has %d" % (len(row), len(v)))
        out.append(sum(a * x for a, x in zip(row, v)))
    return tuple(out)


def mat_mul(A, B):
    """Task 6 (lesson 3). The matrix product A times B, as a new list of lists.

    Entry (i, j) is the dot product of row i of A with column j of B.
    A must have as many columns as B has rows, otherwise raise ValueError.

    mat_mul([[1, 2], [3, 4]], [[5, 6], [7, 8]])          -> [[19, 22], [43, 50]]
    mat_mul([[1, 2, 3]], [[1], [1], [1]])                -> [[6]]
    mat_mul([[1, 2]], [[1, 2]])                          -> raises ValueError
    """
    if any(len(row) != len(B) for row in A):
        raise ValueError("A has %d columns but B has %d rows" % (len(A[0]), len(B)))
    cols = list(zip(*B))
    return [[sum(a * b for a, b in zip(row, col)) for col in cols] for row in A]


def transpose(A):
    """Task 6 (lesson 3). Swap rows and columns. Returns a list of lists.

    transpose([[1, 2, 3], [4, 5, 6]])        -> [[1, 4], [2, 5], [3, 6]]
    """
    return [list(col) for col in zip(*A)]


def make_transform(x, y, theta):
    """Task 7 (lesson 3). The 3x3 homogeneous transform for the pose (x, y, theta).

    make_transform(0, 0, 0)    -> [[1, 0, 0], [0, 1, 0], [0, 0, 1]]  (as floats)
    make_transform(4, 2, a)    -> [[cos a, -sin a, 4], [sin a, cos a, 2], [0, 0, 1]]
    """
    c, s = math.cos(theta), math.sin(theta)
    return [[c, -s, float(x)],
            [s, c, float(y)],
            [0.0, 0.0, 1.0]]


def apply_transform(T, p):
    """Task 7 (lesson 3). Apply the 3x3 transform T to the 2-D point p. Returns (x, y).

    T = make_transform(4.0, 2.0, math.radians(60))
    apply_transform(T, (1.5, 0.3))           -> (4.490..., 3.449...)

    Hint: append a 1 to the point, multiply, and drop the final 1.
    """
    x, y, _one = mat_vec(T, (p[0], p[1], 1.0))
    return (x, y)


def invert_transform(T):
    """Task 7 (lesson 3). The inverse of a rigid 2-D transform T, as a 3x3 list.

    It undoes T: apply_transform(invert_transform(T), apply_transform(T, p)) gives p back,
    and mat_mul(T, invert_transform(T)) is the identity.
    Use the shortcut from the lesson: the rotation part becomes its transpose R^T,
    and the translation part becomes -R^T t.
    """
    Rt = [[T[0][0], T[1][0]],
          [T[0][1], T[1][1]]]
    tx, ty = mat_vec(Rt, (T[0][2], T[1][2]))
    return [[Rt[0][0], Rt[0][1], -tx],
            [Rt[1][0], Rt[1][1], -ty],
            [0.0, 0.0, 1.0]]


# ---------------------------------------------------------------- lesson 4: derivatives and gradients

def derivative(f, x, h=1e-5):
    """Task 8 (lesson 4). The slope of the function f at x, by the central difference.

    derivative(lambda x: x ** 2, 3.0)        -> 6.0 (approximately)
    derivative(math.sin, 0.0)                -> 1.0 (approximately)
    """
    return (f(x + h) - f(x - h)) / (2 * h)


def gradient(f, p, h=1e-5):
    """Task 8 (lesson 4). The gradient of f at the point p, as a tuple of partial derivatives.

    f takes ONE argument, a point (a tuple), and returns a number. Nudge one
    coordinate at a time by +h and -h, and call f with tuples.

    bowl = lambda p: p[0] ** 2 + 3 * p[1] ** 2
    gradient(bowl, (1.0, 2.0))               -> (2.0, 12.0) (approximately)
    """
    g = []
    for i in range(len(p)):
        up = list(p)
        up[i] += h
        down = list(p)
        down[i] -= h
        g.append((f(tuple(up)) - f(tuple(down))) / (2 * h))
    return tuple(g)


def gradient_descent(f, start, lr, steps, h=1e-5):
    """Task 9 (lesson 4). Run gradient descent and return EVERY point visited.

    Start at `start`, then take `steps` steps of p <- p - lr * gradient(f, p).
    Return a list of tuples: [start, after step 1, ..., after the last step],
    so it has steps + 1 entries.

    path = gradient_descent(bowl, (4.0, 2.0), lr=0.1, steps=30)
    len(path)                -> 31
    path[0]                  -> (4.0, 2.0)
    path[1]                  -> (3.2, 0.8) (approximately)
    """
    p = tuple(float(x) for x in start)
    path = [p]
    for _ in range(steps):
        g = gradient(f, p, h)
        p = tuple(x - lr * gx for x, gx in zip(p, g))
        path.append(p)
    return path


# ---------------------------------------------------------------- lesson 5: probability and noise

def mean(xs):
    """Task 10 (lesson 5). The average of a list of numbers.

    mean([1, 2, 3, 4])       -> 2.5
    mean([])                 -> raises ValueError
    """
    if len(xs) == 0:
        raise ValueError("mean of an empty list")
    return sum(xs) / len(xs)


def variance(xs):
    """Task 10 (lesson 5). The population variance: the mean squared distance from the mean.

    Divide by len(xs), as in the lesson (not len(xs) - 1).

    variance([1, 2, 3, 4])   -> 1.25
    variance([5, 5, 5])      -> 0.0
    variance([])             -> raises ValueError
    """
    m = mean(xs)
    return sum((x - m) ** 2 for x in xs) / len(xs)


def gaussian_pdf(x, mu, sigma):
    """Task 10 (lesson 5). The Gaussian (normal) probability density at x.

    gaussian_pdf(0.0, 0.0, 1.0)      -> 0.39894...
    gaussian_pdf(2.0, 2.0, 0.05)     -> 7.97884...   (a density can be above 1)
    gaussian_pdf(0.0, 0.0, 0.0)      -> raises ValueError (sigma must be positive)
    """
    if sigma <= 0:
        raise ValueError("sigma must be positive")
    return math.exp(-((x - mu) ** 2) / (2 * sigma ** 2)) / (sigma * math.sqrt(2 * math.pi))


def bayes_update(prior, likelihood):
    """Task 11 (lesson 5). Bayes' rule over a list of possibilities.

    prior       list of probabilities before the measurement (they add up to 1)
    likelihood  list of P(this measurement | possibility i), same length as prior

    Multiply each prior by its likelihood, then divide by the total so the
    result adds up to 1. Return a new list and leave the inputs unchanged.
    Raise ValueError if the lengths differ, or if the total is 0 (the
    measurement is impossible under every possibility).

    bayes_update([0.3, 0.7], [0.9, 0.2])     -> [0.6585..., 0.3414...]
    """
    if len(prior) != len(likelihood):
        raise ValueError("prior and likelihood have different lengths")
    unnormalized = [p * l for p, l in zip(prior, likelihood)]
    total = sum(unnormalized)
    if total == 0:
        raise ValueError("the measurement has zero probability under every possibility")
    return [u / total for u in unnormalized]


# ---------------------------------------------------------------- extras used by later projects

def clamp(value, lo, hi):
    """value limited to the range [lo, hi]."""
    return max(lo, min(hi, value))


def cross2(a, b):
    """The 2-D cross product a_x * b_y - a_y * b_x: positive when b is to the left of a."""
    return a[0] * b[1] - a[1] * b[0]


def lerp(a, b, t):
    """The point a fraction t of the way from point a to point b."""
    return tuple(x + (y - x) * t for x, y in zip(a, b))


def angle_diff(a, b):
    """The signed smallest rotation from angle b to angle a, in (-pi, pi]."""
    return wrap_angle(a - b)
