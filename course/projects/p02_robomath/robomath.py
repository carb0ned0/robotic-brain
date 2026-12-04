"""Project 2: robomath, your own maths library for robots and AI (Tasks 1 to 11).

Fill in each function. Delete the `raise NotImplementedError(...)` line and
write your code in its place. Check your work from the projects folder with:

    python3 check.py p02

Conventions used everywhere in this file:
  vectors   tuples of numbers of any length, such as (3.0, 4.0) or (1, 2, 2);
            return tuples too
  matrices  lists of rows, such as [[1, 0], [0, 1]]; return lists of lists
  angles    radians, counterclockwise positive
Each docstring says exactly what the function must do, with examples.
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
    raise NotImplementedError("Task 1: add")


def sub(a, b):
    """Task 1 (lesson 1). Subtract vector b from vector a: the arrow from b to a.

    sub((5, 7), (2, 3))          -> (3, 4)
    sub((1, 2), (1, 2, 3))       -> raises ValueError
    """
    raise NotImplementedError("Task 1: sub")


def scale(v, k):
    """Task 1 (lesson 1). Multiply every element of v by the number k.

    scale((1, -2), 3)            -> (3, -6)
    scale((0.5, 0.5, 1.0), 2)    -> (1.0, 1.0, 2.0)
    """
    raise NotImplementedError("Task 1: scale")


def dot(a, b):
    """Task 2 (lesson 1). The dot product: multiply matching elements and add them up.

    dot((1, 2, 3), (4, 5, 6))    -> 32
    dot((1, 0), (0, 1))          -> 0      (perpendicular)
    dot((1, 2), (1, 2, 3))       -> raises ValueError
    """
    raise NotImplementedError("Task 2: dot")


def norm(v):
    """Task 2 (lesson 1). The length of v: the square root of the sum of squares.

    norm((3, 4))                 -> 5.0
    norm((1, 2, 2))              -> 3.0
    """
    raise NotImplementedError("Task 2: norm")


def normalize(v):
    """Task 2 (lesson 1). The unit vector pointing the same way as v (length 1).

    normalize((3, 4))            -> (0.6, 0.8)
    normalize((0, 0))            -> raises ValueError (a zero vector has no direction)
    """
    raise NotImplementedError("Task 2: normalize")


def distance(a, b):
    """Task 2 (lesson 1). The straight-line distance between points a and b.

    distance((1, 1), (4, 5))     -> 5.0
    distance((1, 2), (1, 2, 3))  -> raises ValueError
    """
    raise NotImplementedError("Task 2: distance")


def angle_between(a, b):
    """Task 3 (lesson 1). The angle between two vectors, in radians, from 0 to pi.

    angle_between((1, 0), (0, 1))    -> 1.5707... (pi / 2, 90 degrees)
    angle_between((1, 0), (-1, 0))   -> 3.1415... (pi)
    angle_between((3, 4), (6, 8))    -> 0.0
    angle_between((0, 0), (1, 0))    -> raises ValueError

    Clamp the cosine into [-1, 1] before math.acos: rounding can push it to
    1.0000000000000002, and math.acos would then crash.
    """
    raise NotImplementedError("Task 3: angle_between")


def cosine_similarity(a, b):
    """Task 3 (lesson 1). Cosine of the angle between a and b, from -1 to 1.

    cosine_similarity((1, 2), (2, 4))    -> 1.0   (same direction)
    cosine_similarity((1, 0), (0, 1))    -> 0.0   (unrelated)
    cosine_similarity((1, 0), (-1, 0))   -> -1.0  (opposite)
    cosine_similarity((0, 0), (1, 0))    -> raises ValueError
    """
    raise NotImplementedError("Task 3: cosine_similarity")


# ---------------------------------------------------------------- lesson 2: angles

def wrap_angle(a):
    """Task 4 (lesson 2). Wrap any angle (radians) into the range (-pi, pi].

    wrap_angle(math.radians(190))    -> math.radians(-170)
    wrap_angle(math.radians(540))    -> math.pi
    wrap_angle(-math.pi)             -> math.pi    (-180 and 180 degrees are the same; return pi)
    wrap_angle(0.0)                  -> 0.0
    """
    raise NotImplementedError("Task 4: wrap_angle")


def heading_to(start, target):
    """Task 4 (lesson 2). The direction (radians) of the arrow from start to target.

    heading_to((0, 0), (1, 1))       -> 0.785... (pi / 4)
    heading_to((0, 0), (-3, 0))      -> 3.1415... (pi)
    heading_to((2, 2), (2, 0))       -> -1.5707... (-pi / 2)

    Use math.atan2, which takes y first.
    """
    raise NotImplementedError("Task 4: heading_to")


def rotate(v, theta):
    """Task 5 (lesson 2). Rotate the 2-D vector v counterclockwise by theta radians.

    rotate((1, 0), math.pi / 2)              -> (0.0, 1.0)   (tiny rounding errors are fine)
    rotate((2, 1), math.radians(30))         -> (1.232..., 1.866...)
    """
    raise NotImplementedError("Task 5: rotate")


def polar_to_xy(distance, bearing):
    """Task 5 (lesson 2). Turn a lidar return into a point in the sensor's frame.

    distance  how far away the return is (metres)
    bearing   its direction in radians: 0 is straight ahead (+x), positive is to the left

    polar_to_xy(2.0, 0.0)                    -> (2.0, 0.0)
    polar_to_xy(2.0, math.pi / 2)            -> (0.0, 2.0)   (tiny rounding errors are fine)
    polar_to_xy(1.0, math.radians(30))       -> (0.866..., 0.5)
    """
    raise NotImplementedError("Task 5: polar_to_xy")


# ---------------------------------------------------------------- lesson 3: matrices and frames

def mat_vec(A, v):
    """Task 6 (lesson 3). Multiply matrix A by vector v. Returns a tuple.

    mat_vec([[2, 0], [0, 3]], (1, 1))        -> (2, 3)
    mat_vec([[0, -1], [1, 0]], (1, 0))       -> (0, 1)
    mat_vec([[1, 2, 3]], (1, 1))             -> raises ValueError (row length must equal len(v))
    """
    raise NotImplementedError("Task 6: mat_vec")


def mat_mul(A, B):
    """Task 6 (lesson 3). The matrix product A times B, as a new list of lists.

    Entry (i, j) is the dot product of row i of A with column j of B.
    A must have as many columns as B has rows, otherwise raise ValueError.

    mat_mul([[1, 2], [3, 4]], [[5, 6], [7, 8]])          -> [[19, 22], [43, 50]]
    mat_mul([[1, 2, 3]], [[1], [1], [1]])                -> [[6]]
    mat_mul([[1, 2]], [[1, 2]])                          -> raises ValueError
    """
    raise NotImplementedError("Task 6: mat_mul")


def transpose(A):
    """Task 6 (lesson 3). Swap rows and columns. Returns a list of lists.

    transpose([[1, 2, 3], [4, 5, 6]])        -> [[1, 4], [2, 5], [3, 6]]
    """
    raise NotImplementedError("Task 6: transpose")


def make_transform(x, y, theta):
    """Task 7 (lesson 3). The 3x3 homogeneous transform for the pose (x, y, theta).

    make_transform(0, 0, 0)    -> [[1, 0, 0], [0, 1, 0], [0, 0, 1]]  (as floats)
    make_transform(4, 2, a)    -> [[cos a, -sin a, 4], [sin a, cos a, 2], [0, 0, 1]]
    """
    raise NotImplementedError("Task 7: make_transform")


def apply_transform(T, p):
    """Task 7 (lesson 3). Apply the 3x3 transform T to the 2-D point p. Returns (x, y).

    T = make_transform(4.0, 2.0, math.radians(60))
    apply_transform(T, (1.5, 0.3))           -> (4.490..., 3.449...)

    Hint: append a 1 to the point, multiply, and drop the final 1.
    """
    raise NotImplementedError("Task 7: apply_transform")


def invert_transform(T):
    """Task 7 (lesson 3). The inverse of a rigid 2-D transform T, as a 3x3 list.

    It undoes T: apply_transform(invert_transform(T), apply_transform(T, p)) gives p back,
    and mat_mul(T, invert_transform(T)) is the identity.
    Use the shortcut from the lesson: the rotation part becomes its transpose R^T,
    and the translation part becomes -R^T t.
    """
    raise NotImplementedError("Task 7: invert_transform")


# ---------------------------------------------------------------- lesson 4: derivatives and gradients

def derivative(f, x, h=1e-5):
    """Task 8 (lesson 4). The slope of the function f at x, by the central difference.

    derivative(lambda x: x ** 2, 3.0)        -> 6.0 (approximately)
    derivative(math.sin, 0.0)                -> 1.0 (approximately)
    """
    raise NotImplementedError("Task 8: derivative")


def gradient(f, p, h=1e-5):
    """Task 8 (lesson 4). The gradient of f at the point p, as a tuple of partial derivatives.

    f takes ONE argument, a point (a tuple), and returns a number. Nudge one
    coordinate at a time by +h and -h, and call f with tuples.

    bowl = lambda p: p[0] ** 2 + 3 * p[1] ** 2
    gradient(bowl, (1.0, 2.0))               -> (2.0, 12.0) (approximately)
    """
    raise NotImplementedError("Task 8: gradient")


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
    raise NotImplementedError("Task 9: gradient_descent")


# ---------------------------------------------------------------- lesson 5: probability and noise

def mean(xs):
    """Task 10 (lesson 5). The average of a list of numbers.

    mean([1, 2, 3, 4])       -> 2.5
    mean([])                 -> raises ValueError
    """
    raise NotImplementedError("Task 10: mean")


def variance(xs):
    """Task 10 (lesson 5). The population variance: the mean squared distance from the mean.

    Divide by len(xs), as in the lesson (not len(xs) - 1).

    variance([1, 2, 3, 4])   -> 1.25
    variance([5, 5, 5])      -> 0.0
    variance([])             -> raises ValueError
    """
    raise NotImplementedError("Task 10: variance")


def gaussian_pdf(x, mu, sigma):
    """Task 10 (lesson 5). The Gaussian (normal) probability density at x.

    gaussian_pdf(0.0, 0.0, 1.0)      -> 0.39894...
    gaussian_pdf(2.0, 2.0, 0.05)     -> 7.97884...   (a density can be above 1)
    gaussian_pdf(0.0, 0.0, 0.0)      -> raises ValueError (sigma must be positive)
    """
    raise NotImplementedError("Task 10: gaussian_pdf")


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
    raise NotImplementedError("Task 11: bayes_update")
