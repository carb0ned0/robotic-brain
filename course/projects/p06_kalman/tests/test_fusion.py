import math
import random
import unittest

import fusion as F


class Close(unittest.TestCase):
    def assertVecAlmostEqual(self, got, want, places=6):
        got = list(got)
        self.assertEqual(len(got), len(want), "expected %d numbers, got %r" % (len(want), got))
        for g, w in zip(got, want):
            self.assertAlmostEqual(g, w, places=places, msg="got %r, expected %r" % (got, want))

    def assertMatAlmostEqual(self, got, want, places=6):
        self.assertEqual(len(got), len(want))
        for g, w in zip(got, want):
            self.assertVecAlmostEqual(g, w, places)


class Task01_MeanVariance(Close):
    """Task 1 - mean_and_variance (lesson 1)"""

    def test_example(self):
        self.assertVecAlmostEqual(F.mean_and_variance([2.0, 4.0, 4.0, 4.0, 5.0, 5.0, 7.0, 9.0]), (5.0, 4.0))

    def test_single_and_empty(self):
        self.assertVecAlmostEqual(F.mean_and_variance([3.5]), (3.5, 0.0))
        with self.assertRaises(ValueError):
            F.mean_and_variance([])

    def test_noise(self):
        rnd = random.Random(1)
        m, v = F.mean_and_variance([2.0 + rnd.gauss(0, 0.1) for _ in range(20000)])
        self.assertAlmostEqual(m, 2.0, places=2)
        self.assertAlmostEqual(v, 0.01, places=3)


class Task02_Gaussian(Close):
    """Task 2 - gaussian_pdf (lesson 1)"""

    def test_values(self):
        self.assertAlmostEqual(F.gaussian_pdf(0, 0, 1), 0.3989423, places=6)
        self.assertAlmostEqual(F.gaussian_pdf(2.0, 2.0, 0.03), 13.298076, places=5)
        self.assertAlmostEqual(F.gaussian_pdf(1, 0, 1), 0.2419707, places=6)
        self.assertAlmostEqual(F.gaussian_pdf(-1, 0, 1), F.gaussian_pdf(1, 0, 1))

    def test_area_is_one(self):
        area = sum(F.gaussian_pdf(-5 + 0.01 * k, 0.3, 0.7) * 0.01 for k in range(1001))
        self.assertAlmostEqual(area, 1.0, places=3)


class Task03_HistogramUpdate(Close):
    """Task 3 - histogram_update (lesson 2)"""

    def test_examples(self):
        self.assertVecAlmostEqual(F.histogram_update([0.5, 0.5], [0.75, 0.25]), [0.75, 0.25])
        self.assertVecAlmostEqual(F.histogram_update([0.2, 0.3, 0.5], [1.0, 0.0, 1.0]), [0.2 / 0.7, 0.0, 0.5 / 0.7])
        self.assertVecAlmostEqual(F.histogram_update([0.5, 0.5], [3.0, 1.0]), [0.75, 0.25])

    def test_no_side_effects_and_impossible(self):
        b = [0.25] * 4
        F.histogram_update(b, [1, 2, 3, 4])
        self.assertEqual(b, [0.25] * 4)
        with self.assertRaises(ValueError):
            F.histogram_update([1.0, 0.0], [0.0, 1.0])

    def test_lesson_door(self):
        doors = [1, 4, 5, 11, 15]
        b = F.histogram_update([0.05] * 20, [0.8 if c in doors else 0.2 for c in range(20)])
        self.assertAlmostEqual(b[1], 0.1142857, places=6)
        self.assertAlmostEqual(b[0], 0.0285714, places=6)


class Task04_HistogramPredict(Close):
    """Task 4 - histogram_predict (lesson 2)"""

    def test_examples(self):
        self.assertVecAlmostEqual(F.histogram_predict([0, 1, 0, 0], {1: 1.0}), [0, 0, 1, 0])
        self.assertVecAlmostEqual(F.histogram_predict([0, 0, 0, 1], {1: 0.8, 0: 0.2}), [0.8, 0, 0, 0.2])
        self.assertVecAlmostEqual(F.histogram_predict([0, 0, 0, 1], {1: 0.8, 0: 0.2}, wrap=False), [0, 0, 0, 1.0])

    def test_blur_and_total(self):
        b = F.histogram_predict([0.0, 0.0, 1.0, 0.0, 0.0], {0: 0.1, 1: 0.8, 2: 0.1})
        self.assertVecAlmostEqual(b, [0.0, 0.0, 0.1, 0.8, 0.1])
        b = F.histogram_predict([0.1, 0.2, 0.3, 0.4], {-1: 0.5, 1: 0.5})
        self.assertAlmostEqual(sum(b), 1.0)
        self.assertVecAlmostEqual(b, [0.3, 0.2, 0.3, 0.2])

    def test_clamp_at_start(self):
        self.assertVecAlmostEqual(F.histogram_predict([1.0, 0.0, 0.0], {-1: 1.0}, wrap=False), [1.0, 0.0, 0.0])


class Task05_Kalman1D(Close):
    """Task 5 - kalman_predict_1d and kalman_update_1d (lesson 3)"""

    def test_lesson_numbers(self):
        mu, var = F.kalman_update_1d(0.0, 1.0, 0.8, 0.25)
        self.assertVecAlmostEqual((mu, var), (0.64, 0.2))
        mu, var = F.kalman_predict_1d(mu, var, 1.0, 0.1)
        self.assertVecAlmostEqual((mu, var), (1.64, 0.3))
        mu, var = F.kalman_update_1d(mu, var, 1.95, 0.25)
        self.assertVecAlmostEqual((mu, var), (1.809091, 0.136364), places=5)

    def test_extremes(self):
        self.assertVecAlmostEqual(F.kalman_update_1d(5.0, 1e9, 2.0, 1.0), (2.0, 1.0), places=4)
        mu, var = F.kalman_update_1d(5.0, 1.0, 2.0, 1e9)
        self.assertAlmostEqual(mu, 5.0, places=5)

    def test_variance_shrinks(self):
        mu, var = F.kalman_update_1d(0.0, 2.0, 1.0, 3.0)
        self.assertLess(var, 2.0)
        self.assertLess(var, 3.0)
        self.assertAlmostEqual(var, 2.0 * 3.0 / 5.0)


class Task06_KalmanFilter(Close):
    """Task 6 - KalmanFilter (lesson 4)"""

    def test_predict(self):
        kf = F.KalmanFilter([1.0, 2.0], [[1.0, 0.0], [0.0, 1.0]])
        kf.predict([[1, 0.5], [0, 1]], [[0.1, 0], [0, 0.1]])
        self.assertVecAlmostEqual(kf.x, [2.0, 2.0])
        self.assertMatAlmostEqual(kf.P, [[1.35, 0.5], [0.5, 1.1]])

    def test_predict_with_control(self):
        kf = F.KalmanFilter([0.0], [[1.0]])
        kf.predict([[1]], [[0.5]], B=[[2.0]], u=[3.0])
        self.assertVecAlmostEqual(kf.x, [6.0])
        self.assertMatAlmostEqual(kf.P, [[1.5]])

    def test_update_matches_1d(self):
        kf = F.KalmanFilter([0.0], [[1.0]])
        y = kf.update([0.8], [[1]], [[0.25]])
        self.assertVecAlmostEqual(y, [0.8])
        self.assertVecAlmostEqual(kf.x, [0.64])
        self.assertMatAlmostEqual(kf.P, [[0.2]])

    def test_constant_velocity_learns_speed(self):
        rnd = random.Random(3)
        dt = 0.1
        kf = F.KalmanFilter([0.0, 0.0], [[10.0, 0.0], [0.0, 10.0]])
        p = 0.0
        for _ in range(200):
            p += 1.5 * dt
            kf.predict([[1, dt], [0, 1]], [[1e-5, 0], [0, 1e-4]])
            kf.update([p + rnd.gauss(0, 0.3)], [[1, 0]], [[0.09]])
        self.assertAlmostEqual(kf.x[1], 1.5, delta=0.1)
        self.assertLess(kf.P[1][1], 0.01)


class Task07_EKFPredict(Close):
    """Task 7 - PoseEKF.predict (lesson 4)"""

    def test_straight_and_turn(self):
        ekf = F.PoseEKF((0.0, 0.0, 0.0), [[0.0] * 3 for _ in range(3)])
        ekf.predict(1.0, 0.0, 0.0, 0.0)
        self.assertVecAlmostEqual(ekf.x, [1.0, 0.0, 0.0])
        ekf = F.PoseEKF((0.0, 0.0, 0.0), [[0.0] * 3 for _ in range(3)])
        ekf.predict(1.0, math.pi / 2, 0.0, 0.0)
        self.assertVecAlmostEqual(ekf.x, [math.cos(math.pi / 4), math.sin(math.pi / 4), math.pi / 2])

    def test_wraps(self):
        ekf = F.PoseEKF((0.0, 0.0, 3.0))
        ekf.predict(0.0, 0.5, 0.0, 0.0)
        self.assertAlmostEqual(ekf.x[2], 3.5 - 2 * math.pi)

    def test_covariance(self):
        ekf = F.PoseEKF((0.0, 0.0, 0.0), [[0.0, 0, 0], [0, 0.0, 0], [0, 0, 0.01]])
        ekf.predict(2.0, 0.0, 0.0, 0.0)
        # heading uncertainty becomes sideways uncertainty: var_y = d^2 var_theta
        self.assertMatAlmostEqual(ekf.P, [[0, 0, 0], [0, 0.04, 0.02], [0, 0.02, 0.01]])
        ekf = F.PoseEKF((0.0, 0.0, 0.0), [[0.0] * 3 for _ in range(3)])
        ekf.predict(1.0, 0.0, 0.01, 0.0004)
        self.assertMatAlmostEqual(ekf.P, [[0.01, 0, 0], [0, 0.0001, 0.0002], [0, 0.0002, 0.0004]])


class Task08_EKFUpdate(Close):
    """Task 8 - PoseEKF.update_gps (lesson 4)"""

    def test_update(self):
        ekf = F.PoseEKF((0.0, 0.0, 0.0), [[1.0, 0, 0], [0, 1.0, 0], [0, 0, 0.1]])
        self.assertTrue(ekf.update_gps(1.0, -2.0, 1.0))
        self.assertVecAlmostEqual(ekf.x, [0.5, -1.0, 0.0])
        self.assertMatAlmostEqual(ekf.P, [[0.5, 0, 0], [0, 0.5, 0], [0, 0, 0.1]])

    def test_correlated_heading_is_corrected(self):
        ekf = F.PoseEKF((0.0, 0.0, 0.0), [[0.0, 0, 0], [0, 0.04, 0.02], [0, 0.02, 0.01]])
        ekf.update_gps(0.0, 0.5, 0.01)
        self.assertGreater(ekf.x[2], 0.05, "a GPS fix to the left should also turn the heading estimate left")

    def test_gate(self):
        ekf = F.PoseEKF((0.0, 0.0, 0.0), [[1.0, 0, 0], [0, 1.0, 0], [0, 0, 0.1]])
        self.assertFalse(ekf.update_gps(30.0, 0.0, 1.0))
        self.assertVecAlmostEqual(ekf.x, [0.0, 0.0, 0.0])
        self.assertTrue(ekf.update_gps(30.0, 0.0, 1.0, gate=None))
        self.assertAlmostEqual(ekf.x[0], 15.0)

    def test_fusion_beats_gps(self):
        rnd = random.Random(5)
        ekf = F.PoseEKF((0.0, 0.0, 0.0))
        tx, ty, err, gerr = 0.0, 0.0, 0.0, 0.0
        for k in range(1, 601):
            tx += 0.05
            ekf.predict(0.05, 0.0, 0.0001, 0.00001)
            if k % 10 == 0:
                zx, zy = tx + rnd.gauss(0, 1.0), ty + rnd.gauss(0, 1.0)
                ekf.update_gps(zx, zy, 1.0)
                err += math.hypot(ekf.x[0] - tx, ekf.x[1] - ty)
                gerr += math.hypot(zx - tx, zy - ty)
        self.assertLess(err, 0.6 * gerr)
