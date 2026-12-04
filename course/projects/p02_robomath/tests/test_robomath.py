import math
import unittest

import robomath as M


def bowl(p):
    return p[0] ** 2 + 3 * p[1] ** 2


class Close(unittest.TestCase):
    def assertVecAlmostEqual(self, got, want, places=6):
        self.assertEqual(len(got), len(want), "expected %d numbers, got %r" % (len(want), got))
        for g, w in zip(got, want):
            self.assertAlmostEqual(g, w, places=places, msg="got %r, expected %r" % (got, want))

    def assertMatAlmostEqual(self, got, want, places=6):
        self.assertEqual(len(got), len(want), "expected %d rows, got %r" % (len(want), got))
        for g, w in zip(got, want):
            self.assertVecAlmostEqual(g, w, places)


class Task01_AddSubScale(Close):
    """Task 1 - add, sub and scale (lesson 1)"""

    def test_add(self):
        self.assertEqual(M.add((1, 2), (10, 20)), (11, 22))
        self.assertEqual(M.add((1, 2, 3), (1, 1, 1)), (2, 3, 4))

    def test_sub(self):
        self.assertEqual(M.sub((5, 7), (2, 3)), (3, 4))
        self.assertEqual(M.sub((1, 1, 1, 1), (1, 2, 3, 4)), (0, -1, -2, -3))

    def test_scale(self):
        self.assertEqual(M.scale((1, -2), 3), (3, -6))
        self.assertVecAlmostEqual(M.scale((0.5, 0.5, 1.0), 2), (1.0, 1.0, 2.0))

    def test_returns_tuples(self):
        self.assertIsInstance(M.add([1, 2], [3, 4]), tuple)
        self.assertIsInstance(M.sub([1, 2], [3, 4]), tuple)
        self.assertIsInstance(M.scale([1, 2], 2), tuple)

    def test_length_mismatch_raises(self):
        with self.assertRaises(ValueError):
            M.add((1, 2), (1, 2, 3))
        with self.assertRaises(ValueError):
            M.sub((1, 2, 3), (1, 2))


class Task02_DotNormNormalize(Close):
    """Task 2 - dot, norm, normalize and distance (lesson 1)"""

    def test_dot(self):
        self.assertEqual(M.dot((1, 2, 3), (4, 5, 6)), 32)
        self.assertEqual(M.dot((1, 0), (0, 1)), 0)
        with self.assertRaises(ValueError):
            M.dot((1, 2), (1, 2, 3))

    def test_norm(self):
        self.assertAlmostEqual(M.norm((3, 4)), 5.0)
        self.assertAlmostEqual(M.norm((1, 2, 2)), 3.0)
        self.assertAlmostEqual(M.norm((0, 0)), 0.0)

    def test_normalize(self):
        self.assertVecAlmostEqual(M.normalize((3, 4)), (0.6, 0.8))
        self.assertAlmostEqual(M.norm(M.normalize((2, -7, 1))), 1.0)
        self.assertIsInstance(M.normalize([3, 4]), tuple)

    def test_normalize_zero_raises(self):
        with self.assertRaises(ValueError):
            M.normalize((0, 0))

    def test_distance(self):
        self.assertAlmostEqual(M.distance((1, 1), (4, 5)), 5.0)
        self.assertAlmostEqual(M.distance((2, 2, 2), (2, 2, 2)), 0.0)
        with self.assertRaises(ValueError):
            M.distance((1, 2), (1, 2, 3))


class Task03_AnglesAndSimilarity(Close):
    """Task 3 - angle_between and cosine_similarity (lesson 1)"""

    def test_angle_between(self):
        self.assertAlmostEqual(M.angle_between((1, 0), (0, 1)), math.pi / 2)
        self.assertAlmostEqual(M.angle_between((1, 0), (1, 1)), math.pi / 4)
        self.assertAlmostEqual(M.angle_between((1, 0), (-1, 0)), math.pi)

    def test_same_direction_does_not_crash(self):
        # Without clamping, rounding pushes the cosine just above 1 for these vectors.
        a = (0.5, -1.5, 1.8)
        b = tuple(x * 0.3 for x in a)
        self.assertAlmostEqual(M.angle_between(a, b), 0.0, places=6)
        self.assertAlmostEqual(M.angle_between((3, 4), (6, 8)), 0.0, places=6)

    def test_angle_zero_vector_raises(self):
        with self.assertRaises(ValueError):
            M.angle_between((0, 0), (1, 0))

    def test_cosine_similarity(self):
        self.assertAlmostEqual(M.cosine_similarity((1, 2), (2, 4)), 1.0)
        self.assertAlmostEqual(M.cosine_similarity((1, 0), (0, 1)), 0.0)
        self.assertAlmostEqual(M.cosine_similarity((1, 0), (-1, 0)), -1.0)
        self.assertAlmostEqual(M.cosine_similarity((0.9, 0.1, 0.0, 0.3), (0.85, 0.15, 0.05, 0.35)), 0.9946332, places=6)

    def test_cosine_zero_vector_raises(self):
        with self.assertRaises(ValueError):
            M.cosine_similarity((0, 0, 0), (1, 2, 3))


class Task04_WrapAndHeading(Close):
    """Task 4 - wrap_angle and heading_to (lesson 2)"""

    def test_wrap_examples(self):
        for deg, want in [(190, -170), (-190, 170), (360, 0), (540, 180), (180, 180), (-180, 180), (0, 0), (90, 90), (-90, -90)]:
            got = math.degrees(M.wrap_angle(math.radians(deg)))
            self.assertAlmostEqual(got, want, places=6, msg="wrap_angle(%d degrees) gave %.6f degrees, expected %d" % (deg, got, want))

    def test_wrap_big_angles(self):
        self.assertAlmostEqual(M.wrap_angle(10 * math.pi + 0.1), 0.1, places=6)
        self.assertAlmostEqual(M.wrap_angle(-10 * math.pi - 0.1), -0.1, places=6)

    def test_wrap_range(self):
        a = -20.0
        while a < 20.0:
            w = M.wrap_angle(a)
            self.assertTrue(-math.pi < w <= math.pi, "wrap_angle(%r) = %r is outside (-pi, pi]" % (a, w))
            self.assertAlmostEqual(math.cos(w), math.cos(a), places=6)
            self.assertAlmostEqual(math.sin(w), math.sin(a), places=6)
            a += 0.37

    def test_heading_to(self):
        self.assertAlmostEqual(M.heading_to((0, 0), (1, 1)), math.pi / 4)
        self.assertAlmostEqual(M.heading_to((0, 0), (-3, 0)), math.pi)
        self.assertAlmostEqual(M.heading_to((2, 2), (2, 0)), -math.pi / 2)
        self.assertAlmostEqual(M.heading_to((1, 1), (0, 1 - math.sqrt(3))), math.radians(-120))


class Task05_RotateAndPolar(Close):
    """Task 5 - rotate and polar_to_xy (lesson 2)"""

    def test_rotate(self):
        self.assertVecAlmostEqual(M.rotate((1, 0), math.pi / 2), (0.0, 1.0))
        self.assertVecAlmostEqual(M.rotate((2, 1), math.radians(30)), (1.2320508, 1.8660254))
        self.assertVecAlmostEqual(M.rotate((1, 0), math.pi), (-1.0, 0.0))

    def test_rotate_keeps_length_and_undoes(self):
        v = (2.0, -1.5)
        r = M.rotate(v, 0.7)
        self.assertAlmostEqual(math.hypot(*r), math.hypot(*v))
        self.assertVecAlmostEqual(M.rotate(r, -0.7), v)

    def test_polar_to_xy(self):
        self.assertVecAlmostEqual(M.polar_to_xy(2.0, 0.0), (2.0, 0.0))
        self.assertVecAlmostEqual(M.polar_to_xy(2.0, math.pi / 2), (0.0, 2.0))
        self.assertVecAlmostEqual(M.polar_to_xy(1.0, math.radians(30)), (0.8660254, 0.5))
        self.assertVecAlmostEqual(M.polar_to_xy(1.5, math.radians(-90)), (0.0, -1.5))


class Task06_Matrices(Close):
    """Task 6 - mat_vec, mat_mul and transpose (lesson 3)"""

    def test_mat_vec(self):
        self.assertEqual(M.mat_vec([[2, 0], [0, 3]], (1, 1)), (2, 3))
        self.assertEqual(M.mat_vec([[0, -1], [1, 0]], (1, 0)), (0, 1))
        self.assertEqual(M.mat_vec([[1, 2, 3], [4, 5, 6]], (1, 0, -1)), (-2, -2))
        self.assertIsInstance(M.mat_vec([[1, 0], [0, 1]], [1, 2]), tuple)

    def test_mat_vec_mismatch(self):
        with self.assertRaises(ValueError):
            M.mat_vec([[1, 2, 3]], (1, 1))

    def test_mat_mul(self):
        self.assertEqual(M.mat_mul([[1, 2], [3, 4]], [[5, 6], [7, 8]]), [[19, 22], [43, 50]])
        self.assertEqual(M.mat_mul([[1, 2, 3]], [[1], [1], [1]]), [[6]])
        self.assertEqual(M.mat_mul([[1, 2], [3, 4], [5, 6]], [[1, 0, 2], [0, 1, 3]]), [[1, 2, 8], [3, 4, 18], [5, 6, 28]])

    def test_mat_mul_rotations_add_up(self):
        def rot(t):
            return [[math.cos(t), -math.sin(t)], [math.sin(t), math.cos(t)]]
        self.assertMatAlmostEqual(M.mat_mul(rot(math.radians(60)), rot(math.radians(30))), rot(math.radians(90)))

    def test_mat_mul_mismatch(self):
        with self.assertRaises(ValueError):
            M.mat_mul([[1, 2]], [[1, 2]])

    def test_transpose(self):
        t = M.transpose([[1, 2, 3], [4, 5, 6]])
        self.assertEqual(t, [[1, 4], [2, 5], [3, 6]])
        self.assertTrue(all(isinstance(row, list) for row in t), "transpose should return a list of lists")

    def test_results_are_new_lists(self):
        A = [[1, 2], [3, 4]]
        I = [[1, 0], [0, 1]]
        P = M.mat_mul(A, I)
        P[0][0] = 99
        self.assertEqual(A[0][0], 1, "mat_mul must not return or change its inputs")
        self.assertTrue(all(isinstance(row, list) for row in M.mat_mul(A, I)))


class Task07_Transforms(Close):
    """Task 7 - make_transform, apply_transform and invert_transform (lesson 3)"""

    def test_identity(self):
        self.assertMatAlmostEqual(M.make_transform(0, 0, 0), [[1, 0, 0], [0, 1, 0], [0, 0, 1]])

    def test_make_transform(self):
        a = math.radians(60)
        self.assertMatAlmostEqual(M.make_transform(4, 2, a),
                                  [[math.cos(a), -math.sin(a), 4], [math.sin(a), math.cos(a), 2], [0, 0, 1]])

    def test_apply_lesson_example(self):
        T = M.make_transform(4.0, 2.0, math.radians(60))
        p = M.apply_transform(T, (1.5, 0.3))
        self.assertEqual(len(p), 2, "apply_transform should return just (x, y)")
        self.assertVecAlmostEqual(p, (4.4901924, 3.4490381))

    def test_chain(self):
        T_world_robot = M.make_transform(4.0, 2.0, math.radians(60))
        T_robot_lidar = M.make_transform(0.2, 0.0, 0.0)
        T_world_lidar = M.mat_mul(T_world_robot, T_robot_lidar)
        self.assertVecAlmostEqual(M.apply_transform(T_world_lidar, (1.5, 0.3)), (4.5901924, 3.6222432))

    def test_invert(self):
        T = M.make_transform(-1.5, 3.0, 2.2)
        Ti = M.invert_transform(T)
        self.assertMatAlmostEqual(M.mat_mul(T, Ti), [[1, 0, 0], [0, 1, 0], [0, 0, 1]])
        self.assertMatAlmostEqual(M.mat_mul(Ti, T), [[1, 0, 0], [0, 1, 0], [0, 0, 1]])
        for p in [(0, 0), (1.5, 0.3), (-2, 7)]:
            self.assertVecAlmostEqual(M.apply_transform(Ti, M.apply_transform(T, p)), p)


class Task08_DerivativesAndGradients(Close):
    """Task 8 - derivative and gradient (lesson 4)"""

    def test_derivative(self):
        self.assertAlmostEqual(M.derivative(lambda x: x ** 2, 3.0), 6.0, places=5)
        self.assertAlmostEqual(M.derivative(math.sin, 0.0), 1.0, places=6)
        self.assertAlmostEqual(M.derivative(lambda t: 0.5 * t ** 2, 4.0), 4.0, places=5)

    def test_derivative_custom_step(self):
        self.assertAlmostEqual(M.derivative(lambda x: x ** 3, 1.0, h=0.1), 3.01, places=6)

    def test_gradient(self):
        self.assertVecAlmostEqual(M.gradient(bowl, (1.0, 2.0)), (2.0, 12.0), places=4)
        self.assertVecAlmostEqual(M.gradient(bowl, (0.0, 0.0)), (0.0, 0.0), places=6)
        self.assertIsInstance(M.gradient(bowl, (1.0, 2.0)), tuple)

    def test_gradient_3d(self):
        f = lambda p: p[0] * p[1] + p[2] ** 2
        self.assertVecAlmostEqual(M.gradient(f, (2.0, 3.0, -1.0)), (3.0, 2.0, -2.0), places=4)

    def test_gradient_calls_f_with_tuples(self):
        seen = []

        def f(p):
            seen.append(type(p))
            return p[0] + p[1]
        M.gradient(f, (1.0, 1.0))
        self.assertTrue(seen and all(t is tuple for t in seen), "gradient should call f with tuples, it used %r" % set(seen))


class Task09_GradientDescent(Close):
    """Task 9 - gradient_descent (lesson 4)"""

    def test_path_shape(self):
        path = M.gradient_descent(bowl, (4.0, 2.0), lr=0.1, steps=30)
        self.assertEqual(len(path), 31, "steps=30 should give 31 points: the start plus one per step")
        self.assertVecAlmostEqual(path[0], (4.0, 2.0))
        self.assertTrue(all(isinstance(p, tuple) for p in path), "every point should be a tuple")

    def test_first_step(self):
        path = M.gradient_descent(bowl, (4.0, 2.0), lr=0.1, steps=1)
        self.assertVecAlmostEqual(path[1], (3.2, 0.8), places=4)

    def test_converges(self):
        path = M.gradient_descent(bowl, (4.0, 2.0), lr=0.1, steps=30)
        self.assertLess(bowl(path[-1]), 1e-4)

    def test_too_big_diverges(self):
        path = M.gradient_descent(bowl, (4.0, 2.0), lr=0.35, steps=30)
        self.assertGreater(bowl(path[-1]), bowl(path[0]))

    def test_zero_steps(self):
        self.assertEqual(len(M.gradient_descent(bowl, (1.0, 1.0), 0.1, 0)), 1)


class Task10_Statistics(Close):
    """Task 10 - mean, variance and gaussian_pdf (lesson 5)"""

    def test_mean(self):
        self.assertAlmostEqual(M.mean([1, 2, 3, 4]), 2.5)
        self.assertAlmostEqual(M.mean([-1.5]), -1.5)

    def test_variance(self):
        self.assertAlmostEqual(M.variance([1, 2, 3, 4]), 1.25)
        self.assertAlmostEqual(M.variance([5, 5, 5]), 0.0)
        self.assertAlmostEqual(M.variance([2.0, 4.0]), 1.0)

    def test_empty_raises(self):
        with self.assertRaises(ValueError):
            M.mean([])
        with self.assertRaises(ValueError):
            M.variance([])

    def test_gaussian_pdf(self):
        self.assertAlmostEqual(M.gaussian_pdf(0.0, 0.0, 1.0), 0.3989423, places=6)
        self.assertAlmostEqual(M.gaussian_pdf(2.0, 2.0, 0.05), 7.9788456, places=5)
        self.assertAlmostEqual(M.gaussian_pdf(1.0, 0.0, 1.0), 0.2419707, places=6)
        self.assertAlmostEqual(M.gaussian_pdf(-1.3, 0.2, 0.7), M.gaussian_pdf(1.7, 0.2, 0.7), places=9)

    def test_gaussian_area_is_one(self):
        dx = 0.001
        area = sum(M.gaussian_pdf(-1.0 + i * dx, 0.5, 0.25) * dx for i in range(3000))
        self.assertAlmostEqual(area, 1.0, places=3)

    def test_bad_sigma(self):
        with self.assertRaises(ValueError):
            M.gaussian_pdf(0.0, 0.0, 0.0)
        with self.assertRaises(ValueError):
            M.gaussian_pdf(0.0, 0.0, -1.0)


class Task11_BayesUpdate(Close):
    """Task 11 - bayes_update (lesson 5)"""

    def test_door_example(self):
        self.assertVecAlmostEqual(M.bayes_update([0.3, 0.7], [0.9, 0.2]), (0.27 / 0.41, 0.14 / 0.41))

    def test_corridor(self):
        post = M.bayes_update([0.2] * 5, [0.2, 0.9, 0.2, 0.9, 0.2])
        self.assertVecAlmostEqual(post, (0.04 / 0.48, 0.18 / 0.48, 0.04 / 0.48, 0.18 / 0.48, 0.04 / 0.48))
        self.assertAlmostEqual(sum(post), 1.0)

    def test_returns_new_list(self):
        prior = [0.5, 0.5]
        like = [0.8, 0.4]
        post = M.bayes_update(prior, like)
        self.assertIsInstance(post, list)
        self.assertEqual(prior, [0.5, 0.5], "bayes_update must not change the prior list")
        self.assertEqual(like, [0.8, 0.4], "bayes_update must not change the likelihood list")

    def test_errors(self):
        with self.assertRaises(ValueError):
            M.bayes_update([0.5, 0.5], [0.1, 0.2, 0.3])
        with self.assertRaises(ValueError):
            M.bayes_update([1.0, 0.0], [0.0, 0.7])


if __name__ == "__main__":
    unittest.main()
