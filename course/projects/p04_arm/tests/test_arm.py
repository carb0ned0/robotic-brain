import math
import random
import unittest

import arm as A


class Close(unittest.TestCase):
    def assertVecAlmostEqual(self, got, want, places=6):
        got = list(got)
        self.assertEqual(len(got), len(want), "expected %d numbers, got %r" % (len(want), got))
        for g, w in zip(got, want):
            self.assertAlmostEqual(g, w, places=places, msg="got %r, expected %r" % (got, want))

    def hand(self, thetas, lengths):
        """Reference forward kinematics, so later tasks do not depend on your Task 2."""
        x = y = a = 0.0
        for t, l in zip(thetas, lengths):
            a += t
            x += l * math.cos(a)
            y += l * math.sin(a)
        return x, y


class Task01_Workspace(Close):
    """Task 1 - workspace_radii and is_reachable (lesson 1)"""

    def test_radii(self):
        self.assertVecAlmostEqual(A.workspace_radii([0.5, 0.3]), (0.2, 0.8))
        self.assertVecAlmostEqual(A.workspace_radii([0.4, 0.4]), (0.0, 0.8))
        self.assertVecAlmostEqual(A.workspace_radii([0.5, 0.3, 0.1]), (0.1, 0.9))
        self.assertVecAlmostEqual(A.workspace_radii([0.2, 0.6, 0.1]), (0.3, 0.9))
        self.assertVecAlmostEqual(A.workspace_radii([0.3, 0.3, 0.3]), (0.0, 0.9))

    def test_reachable(self):
        L = [0.5, 0.3]
        self.assertTrue(A.is_reachable(0.6, 0.2, L))
        self.assertFalse(A.is_reachable(0.85, 0.0, L))
        self.assertFalse(A.is_reachable(0.1, 0.1, L))
        self.assertTrue(A.is_reachable(0.0, -0.4, L))
        self.assertTrue(A.is_reachable(0.8, 0.0, L))
        self.assertTrue(A.is_reachable(0.0, 0.2, L))
        self.assertTrue(A.is_reachable(0.0, 0.0, [0.4, 0.4]))


class Task02_Forward(Close):
    """Task 2 - forward (lesson 2)"""

    def test_simple_poses(self):
        self.assertVecAlmostEqual(A.forward([0, 0], [0.5, 0.3]), (0.8, 0.0, 0.0))
        self.assertVecAlmostEqual(A.forward([math.pi / 2, 0], [0.5, 0.3]), (0.0, 0.8, math.pi / 2))
        self.assertVecAlmostEqual(A.forward([0, math.pi / 2], [0.5, 0.3]), (0.5, 0.3, math.pi / 2))

    def test_three_links(self):
        self.assertVecAlmostEqual(A.forward([math.pi / 2, -math.pi / 2, -math.pi / 2], [0.5, 0.3, 0.1]),
                                  (0.3, 0.4, -math.pi / 2))

    def test_lesson_example(self):
        self.assertVecAlmostEqual(A.forward([math.radians(30), math.radians(45)], [0.5, 0.3]),
                                  (0.5106584, 0.5397777, math.radians(75)), places=6)

    def test_phi_is_wrapped(self):
        _x, _y, phi = A.forward([3.0, 3.0], [1.0, 1.0])
        self.assertAlmostEqual(phi, 6.0 - 2 * math.pi)

    def test_random_against_reference(self):
        rnd = random.Random(1)
        for _ in range(20):
            n = rnd.randint(1, 5)
            th = [rnd.uniform(-3, 3) for _ in range(n)]
            ls = [rnd.uniform(0.1, 1) for _ in range(n)]
            x, y, _ = A.forward(th, ls)
            self.assertVecAlmostEqual((x, y), self.hand(th, ls))


class Task03_JointPositions(Close):
    """Task 3 - joint_positions (lesson 2)"""

    def test_l_shape(self):
        pts = A.joint_positions([math.pi / 2, -math.pi / 2], [0.5, 0.3])
        self.assertEqual(len(pts), 3)
        for got, want in zip(pts, [(0, 0), (0, 0.5), (0.3, 0.5)]):
            self.assertVecAlmostEqual(got, want)

    def test_hand_is_last(self):
        th, ls = [0.3, -1.1, 0.7, 0.2], [0.4, 0.3, 0.2, 0.1]
        pts = A.joint_positions(th, ls)
        self.assertEqual(len(pts), 5)
        self.assertVecAlmostEqual(pts[0], (0.0, 0.0))
        self.assertVecAlmostEqual(pts[-1], self.hand(th, ls))
        for k in range(1, 5):
            seg = math.hypot(pts[k][0] - pts[k - 1][0], pts[k][1] - pts[k - 1][1])
            self.assertAlmostEqual(seg, ls[k - 1], msg="link %d has the wrong length" % k)


class Task04_Jacobian(Close):
    """Task 4 - jacobian (lesson 2)"""

    def test_docstring_example(self):
        J = A.jacobian([0, math.pi / 2], [0.5, 0.3])
        self.assertEqual(len(J), 2)
        self.assertVecAlmostEqual(J[0], [-0.3, -0.3], places=5)
        self.assertVecAlmostEqual(J[1], [0.5, 0.0], places=5)

    def test_matches_exact_two_link(self):
        l1, l2 = 0.5, 0.3
        for t1, t2 in [(0.3, 0.9), (-1.2, 2.0), (2.5, -0.4)]:
            J = A.jacobian([t1, t2], [l1, l2])
            exact = [[-l1 * math.sin(t1) - l2 * math.sin(t1 + t2), -l2 * math.sin(t1 + t2)],
                     [l1 * math.cos(t1) + l2 * math.cos(t1 + t2), l2 * math.cos(t1 + t2)]]
            self.assertVecAlmostEqual(J[0], exact[0], places=5)
            self.assertVecAlmostEqual(J[1], exact[1], places=5)

    def test_three_links_and_no_side_effects(self):
        th = [0.2, 0.4, -0.3]
        J = A.jacobian(th, [0.4, 0.3, 0.2])
        self.assertEqual([len(J[0]), len(J[1])], [3, 3])
        self.assertEqual(th, [0.2, 0.4, -0.3], "jacobian must not change the thetas list")
        # the last joint only swings the last link: its column is (-l3 sin a, l3 cos a)
        a = sum(th)
        self.assertVecAlmostEqual([J[0][2], J[1][2]], [-0.2 * math.sin(a), 0.2 * math.cos(a)], places=5)


class Task05_IKAnalytic(Close):
    """Task 5 - ik_analytic (lesson 3)"""

    def test_docstring_examples(self):
        self.assertVecAlmostEqual(A.ik_analytic(0.8, 0.0, 0.5, 0.3), (0.0, 0.0))
        self.assertVecAlmostEqual(A.ik_analytic(0.5, 0.3, 0.5, 0.3), (0.0, math.pi / 2))
        self.assertIsNone(A.ik_analytic(0.9, 0.0, 0.5, 0.3))
        self.assertIsNone(A.ik_analytic(0.05, 0.05, 0.5, 0.3))

    def test_both_solutions_reach(self):
        for x, y in [(0.62, 0.18), (-0.3, 0.5), (0.1, -0.6), (-0.55, -0.2)]:
            down = A.ik_analytic(x, y, 0.5, 0.3)
            up = A.ik_analytic(x, y, 0.5, 0.3, elbow_up=True)
            self.assertVecAlmostEqual(self.hand(down, [0.5, 0.3]), (x, y))
            self.assertVecAlmostEqual(self.hand(up, [0.5, 0.3]), (x, y))
            self.assertGreater(down[1], 0, "elbow down means theta2 > 0")
            self.assertLess(up[1], 0, "elbow up means theta2 < 0")
            self.assertTrue(-math.pi < down[0] <= math.pi)

    def test_lesson_values(self):
        self.assertVecAlmostEqual(A.ik_analytic(0.62, 0.18, 0.5, 0.3), (-0.1833135, 1.3119143), places=5)
        self.assertVecAlmostEqual(A.ik_analytic(0.62, 0.18, 0.5, 0.3, True), (0.7484248, -1.3119143), places=5)

    def test_rounding_at_full_stretch(self):
        x, y = 0.8 * math.cos(1.1), 0.8 * math.sin(1.1)
        sol = A.ik_analytic(x, y, 0.5, 0.3)
        self.assertIsNotNone(sol, "a point exactly at full stretch is reachable (clamp cos(theta2))")
        self.assertAlmostEqual(sol[0], 1.1, places=5)


class Task06_IKNumeric(Close):
    """Task 6 - ik_numeric (lesson 3)"""

    def test_two_solutions_from_two_starts(self):
        q, ok = A.ik_numeric((0.62, 0.18), [0.0, 0.5], [0.5, 0.3])
        self.assertTrue(ok)
        self.assertVecAlmostEqual(q, [-0.1833135, 1.3119143], places=4)
        q, ok = A.ik_numeric((0.62, 0.18), [1.0, -1.0], [0.5, 0.3])
        self.assertTrue(ok)
        self.assertVecAlmostEqual(q, [0.7484248, -1.3119143], places=4)

    def test_three_links(self):
        start = [0.1, 0.2, 0.3]
        q, ok = A.ik_numeric((0.3, 0.55), start, [0.4, 0.3, 0.2])
        self.assertTrue(ok)
        self.assertIsInstance(q, list)
        self.assertEqual(start, [0.1, 0.2, 0.3], "ik_numeric must not change the caller's list")
        self.assertVecAlmostEqual(self.hand(q, [0.4, 0.3, 0.2]), (0.3, 0.55), places=5)

    def test_unreachable(self):
        q, ok = A.ik_numeric((2.0, 0.0), [0.3, 0.3], [0.5, 0.3], max_iter=300)
        self.assertFalse(ok)
        x, y = self.hand(q, [0.5, 0.3])
        self.assertGreater(x, 0.79, "the hand should stretch towards an unreachable target")


class Task07_Trace(Close):
    """Task 7 - trace (lesson 3)"""

    def test_counts(self):
        out = A.trace([(0.6, 0.0), (0.6, 0.05)], [0.0, 0.5], [0.5, 0.3], step=0.01)
        self.assertEqual(len(out), 6)
        out = A.trace([(0.5, 0.1), (0.6, 0.1), (0.6, 0.2)], [0.0, 0.5], [0.5, 0.3], step=0.03)
        self.assertEqual(len(out), 1 + 4 + 4)

    def test_follows_the_path(self):
        square = [(0.45, 0.1), (0.65, 0.1), (0.65, 0.3), (0.45, 0.3), (0.45, 0.1)]
        out = A.trace(square, [0.3, 1.2], [0.5, 0.3], step=0.02)
        self.assertEqual(len(out), 41)
        self.assertVecAlmostEqual(self.hand(out[0], [0.5, 0.3]), square[0], places=5)
        self.assertVecAlmostEqual(self.hand(out[10], [0.5, 0.3]), square[1], places=5)
        self.assertVecAlmostEqual(self.hand(out[-1], [0.5, 0.3]), square[-1], places=5)

    def test_smooth(self):
        circle = [(0.55 + 0.15 * math.cos(2 * math.pi * k / 24), 0.25 + 0.15 * math.sin(2 * math.pi * k / 24))
                  for k in range(25)]
        out = A.trace(circle, [0.2, 1.0], [0.5, 0.3], step=0.01)
        biggest = max(max(abs(a - b) for a, b in zip(p, q)) for p, q in zip(out, out[1:]))
        self.assertLess(biggest, 0.2, "joints jumped between neighbouring points: warm-start each solve")
