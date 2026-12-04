"""Small matrix helpers and reference estimators (Module 6), standard library only.

A matrix is a list of rows, e.g. [[1, 0], [0, 1]]. A vector is a plain list of numbers.

    identity(n)            n x n identity matrix
    zeros(r, c)            r x c matrix of zeros
    transpose(A)
    mat_mul(A, B)          matrix product
    mat_vec(A, v)          matrix times vector, returns a vector
    mat_add(A, B), mat_sub(A, B), mat_scale(A, s)
    vec_add(a, b), vec_sub(a, b)
    mat_inv(A)             inverse by Gauss-Jordan elimination (fine for small matrices)
    wrap_angle(a)          an angle wrapped into (-pi, pi]

Reference estimators used by later projects: KalmanFilter and PoseEKF.
"""
import math


def identity(n):
    return [[1.0 if i == j else 0.0 for j in range(n)] for i in range(n)]


def zeros(r, c):
    return [[0.0] * c for _ in range(r)]


def transpose(A):
    return [list(row) for row in zip(*A)]


def mat_mul(A, B):
    if len(A[0]) != len(B):
        raise ValueError("cannot multiply a %dx%d matrix by a %dx%d matrix" % (len(A), len(A[0]), len(B), len(B[0])))
    Bt = transpose(B)
    return [[sum(a * b for a, b in zip(row, col)) for col in Bt] for row in A]


def mat_vec(A, v):
    if len(A[0]) != len(v):
        raise ValueError("cannot multiply a %dx%d matrix by a vector of length %d" % (len(A), len(A[0]), len(v)))
    return [sum(a * b for a, b in zip(row, v)) for row in A]


def mat_add(A, B):
    return [[a + b for a, b in zip(ra, rb)] for ra, rb in zip(A, B)]


def mat_sub(A, B):
    return [[a - b for a, b in zip(ra, rb)] for ra, rb in zip(A, B)]


def mat_scale(A, s):
    return [[a * s for a in row] for row in A]


def vec_add(a, b):
    return [x + y for x, y in zip(a, b)]


def vec_sub(a, b):
    return [x - y for x, y in zip(a, b)]


def mat_inv(A):
    n = len(A)
    M = [list(map(float, row)) + e for row, e in zip(A, identity(n))]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        if abs(M[p][c]) < 1e-15:
            raise ValueError("matrix is singular and cannot be inverted")
        M[c], M[p] = M[p], M[c]
        piv = M[c][c]
        M[c] = [v / piv for v in M[c]]
        for r in range(n):
            if r != c and M[r][c] != 0.0:
                f = M[r][c]
                M[r] = [a - f * b for a, b in zip(M[r], M[c])]
    return [row[n:] for row in M]


def wrap_angle(a):
    return math.atan2(math.sin(a), math.cos(a))


class KalmanFilter:
    """Reference linear Kalman filter. x is a list, P a matrix."""

    def __init__(self, x, P):
        self.x = [float(v) for v in x]
        self.P = [list(map(float, r)) for r in P]

    def predict(self, F, Q, B=None, u=None):
        self.x = mat_vec(F, self.x)
        if B is not None and u is not None:
            self.x = vec_add(self.x, mat_vec(B, u))
        self.P = mat_add(mat_mul(mat_mul(F, self.P), transpose(F)), Q)

    def update(self, z, H, R):
        y = vec_sub(z, mat_vec(H, self.x))
        S = mat_add(mat_mul(mat_mul(H, self.P), transpose(H)), R)
        Kg = mat_mul(mat_mul(self.P, transpose(H)), mat_inv(S))
        self.x = vec_add(self.x, mat_vec(Kg, y))
        self.P = mat_mul(mat_sub(identity(len(self.x)), mat_mul(Kg, H)), self.P)
        return y


class PoseEKF:
    """Reference EKF for a planar robot: state (x, y, theta), odometry predict, GPS update."""

    def __init__(self, pose=(0.0, 0.0, 0.0), P=None):
        self.x = [float(v) for v in pose]
        self.P = P if P is not None else [[0.01, 0, 0], [0, 0.01, 0], [0, 0, 0.0025]]

    def predict(self, d, dtheta, q_d, q_theta):
        th = self.x[2] + dtheta / 2
        c, s = math.cos(th), math.sin(th)
        self.x = [self.x[0] + d * c, self.x[1] + d * s, wrap_angle(self.x[2] + dtheta)]
        F = [[1, 0, -d * s], [0, 1, d * c], [0, 0, 1]]
        V = [[c, -0.5 * d * s], [s, 0.5 * d * c], [0, 1]]
        M = [[q_d, 0], [0, q_theta]]
        self.P = mat_add(mat_mul(mat_mul(F, self.P), transpose(F)), mat_mul(mat_mul(V, M), transpose(V)))

    def update_gps(self, zx, zy, r, gate=13.8):
        H = [[1, 0, 0], [0, 1, 0]]
        y = [zx - self.x[0], zy - self.x[1]]
        S = mat_add(mat_mul(mat_mul(H, self.P), transpose(H)), [[r, 0], [0, r]])
        Si = mat_inv(S)
        if gate is not None and sum(y[i] * Si[i][j] * y[j] for i in range(2) for j in range(2)) > gate:
            return False
        Kg = mat_mul(mat_mul(self.P, transpose(H)), Si)
        self.x = vec_add(self.x, mat_vec(Kg, y))
        self.x[2] = wrap_angle(self.x[2])
        self.P = mat_mul(mat_sub(identity(3), mat_mul(Kg, H)), self.P)
        return True
