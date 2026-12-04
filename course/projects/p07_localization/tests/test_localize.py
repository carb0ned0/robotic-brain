import math
import random
import unittest

import localize as L
from robolib.world import GridMap, demo_map, lidar_scan

ROOM = GridMap.from_strings(["##########",
                             "#........#",
                             "#........#",
                             "#....#...#",
                             "#........#",
                             "##########"], resolution=0.5)


class Close(unittest.TestCase):
    def assertVecAlmostEqual(self, got, want, places=6):
        got = list(got)
        self.assertEqual(len(got), len(want), "expected %d numbers, got %r" % (len(want), got))
        for g, w in zip(got, want):
            self.assertAlmostEqual(g, w, places=places, msg="got %r, expected %r" % (got, want))


class Task01_SampleMotion(Close):
    """Task 1 - sample_motion (lesson 1)"""

    def test_no_noise(self):
        self.assertVecAlmostEqual(L.sample_motion((0, 0, 0), 1.0, math.pi / 2, 0, 0), (0.0, 1.0, math.pi / 2))
        self.assertVecAlmostEqual(L.sample_motion((1, 2, 0.5), 2.0, 0.0, 0, 0),
                                  (1 + 2 * math.cos(0.5), 2 + 2 * math.sin(0.5), 0.5))

    def test_turns_before_moving_and_wraps(self):
        x, y, th = L.sample_motion((0, 0, 3.0), 1.0, 1.0, 0, 0)
        self.assertAlmostEqual(th, 4.0 - 2 * math.pi, places=6)
        self.assertAlmostEqual(x, math.cos(4.0), places=6)
        self.assertAlmostEqual(y, math.sin(4.0), places=6)

    def test_noise_statistics(self):
        rng = random.Random(3)
        pts = [L.sample_motion((0, 0, 0), 1.0, 0.0, 0.1, 0.05, rng) for _ in range(20000)]
        mean_x = sum(p[0] for p in pts) / len(pts)
        sd_th = math.sqrt(sum(p[2] ** 2 for p in pts) / len(pts))
        self.assertAlmostEqual(mean_x, 1.0, delta=0.01)
        self.assertAlmostEqual(sd_th, 0.05, delta=0.003)
        sd_y = math.sqrt(sum(p[1] ** 2 for p in pts) / len(pts))
        self.assertAlmostEqual(sd_y, 0.05, delta=0.004, msg="sideways spread should come from the heading noise")


class Task02_BeamLikelihood(Close):
    """Task 2 - beam_likelihood (lesson 1)"""

    def test_examples(self):
        self.assertAlmostEqual(L.beam_likelihood(2.0, 2.0, 0.5, 8.0), 0.95 * 0.7978845608 + 0.00625, places=6)
        self.assertAlmostEqual(L.beam_likelihood(2.0, 7.0, 0.5, 8.0), 0.00625, places=6)

    def test_eps_and_symmetry(self):
        self.assertAlmostEqual(L.beam_likelihood(3.0, 3.4, 0.2, 10.0, eps=0.0),
                               math.exp(-2.0) / (0.2 * math.sqrt(2 * math.pi)), places=6)
        self.assertAlmostEqual(L.beam_likelihood(3.0, 3.4, 0.2, 10.0), L.beam_likelihood(3.4, 3.0, 0.2, 10.0), places=9)
        self.assertGreater(L.beam_likelihood(1.0, 9.0, 0.1, 10.0), 0.0)


class Task03_Resampling(Close):
    """Task 3 - effective_sample_size and low_variance_resample (lesson 1)"""

    def test_neff(self):
        self.assertAlmostEqual(L.effective_sample_size([1, 1, 1, 1]), 4.0)
        self.assertAlmostEqual(L.effective_sample_size([0.97, 0.01, 0.01, 0.01]), 1 / 0.9412, places=4)
        self.assertAlmostEqual(L.effective_sample_size([5, 0, 0]), 1.0)
        with self.assertRaises(ValueError):
            L.effective_sample_size([0, 0])

    def test_resample_examples(self):
        self.assertEqual(L.low_variance_resample(["a", "b"], [0, 1]), ["b", "b"])
        self.assertEqual(L.low_variance_resample(["a", "b", "c", "d"], [1, 1, 1, 1], random.Random(1)), ["a", "b", "c", "d"])
        with self.assertRaises(ValueError):
            L.low_variance_resample(["a"], [0])

    def test_proportions(self):
        out = L.low_variance_resample(list("abcd"), [0.1, 0.2, 0.3, 0.4] * 1, random.Random(2))
        self.assertEqual(len(out), 4)
        items = list(range(1000))
        weights = [3.0 if i < 250 else 1.0 for i in items]
        out = L.low_variance_resample(items, weights, random.Random(5))
        self.assertEqual(len(out), 1000)
        self.assertAlmostEqual(sum(1 for v in out if v < 250), 500, delta=2,
                               msg="low-variance resampling should copy items almost exactly in proportion")

    def test_one_random_number(self):
        class Count(random.Random):
            calls = 0

            def random(self):
                Count.calls += 1
                return super().random()
        L.low_variance_resample(list(range(50)), [1.0] * 50, Count(1))
        self.assertLessEqual(Count.calls, 1, "use a single random offset, not one draw per sample")


class Task04_ParticleFilter(Close):
    """Task 4 - ParticleFilter (lesson 1)"""

    def test_init(self):
        pf = L.ParticleFilter(ROOM, 200, random.Random(1))
        self.assertEqual(len(pf.particles), 200)
        self.assertEqual(len(pf.weights), 200)
        self.assertAlmostEqual(sum(pf.weights), 1.0)
        for x, y, th in pf.particles:
            self.assertFalse(ROOM.occupied(x, y), "particles must start in free space")
            self.assertTrue(-math.pi <= th <= math.pi)
        self.assertGreater(len({round(p[2], 3) for p in pf.particles}), 150, "headings should be random")

    def test_predict(self):
        pf = L.ParticleFilter(ROOM, 3, random.Random(1))
        pf.particles = [(1.0, 1.0, 0.0), (2.0, 1.0, math.pi / 2), (3.0, 1.5, math.pi)]
        pf.predict(0.5, 0.0, 0.0, 0.0)
        for got, want in zip(pf.particles, [(1.5, 1.0, 0.0), (2.0, 1.5, math.pi / 2), (2.5, 1.5, -math.pi)]):
            self.assertAlmostEqual(got[0], want[0], places=6)
            self.assertAlmostEqual(got[1], want[1], places=6)

    def test_update_prefers_the_true_pose(self):
        truth = (1.2, 1.3, 0.3)
        pf = L.ParticleFilter(ROOM, 4, random.Random(1), sigma=0.2, max_range=6.0)
        pf.particles = [(3.5, 2.2, 1.0), truth, (2.75, 1.25, 0.0), (1.4, 1.3, 0.3)]
        pf.update(lidar_scan(ROOM, truth, 16, 6.0))
        self.assertAlmostEqual(sum(pf.weights), 1.0)
        self.assertEqual(pf.weights[2], 0.0, "a particle inside a wall must get weight 0")
        self.assertGreater(pf.weights[1], 0.9)
        self.assertGreater(pf.weights[3], pf.weights[0], "a pose 0.2 m away should beat one far away")

    def test_update_multiplies_old_weights(self):
        truth = (1.2, 1.3, 0.3)
        pf = L.ParticleFilter(ROOM, 2, random.Random(1), max_range=6.0)
        pf.particles = [truth, truth]
        pf.weights = [0.2, 0.8]
        pf.update(lidar_scan(ROOM, truth, 8, 6.0))
        self.assertVecAlmostEqual(pf.weights, [0.2, 0.8])

    def test_resample(self):
        pf = L.ParticleFilter(ROOM, 4, random.Random(1))
        pf.particles = [(1, 1, 0), (2, 1, 0), (3, 1, 0), (4, 1, 0)]
        pf.weights = [0.25] * 4
        self.assertFalse(pf.resample())
        self.assertEqual(pf.particles, [(1, 1, 0), (2, 1, 0), (3, 1, 0), (4, 1, 0)])
        pf.weights = [0.0, 0.9, 0.1, 0.0]
        self.assertTrue(pf.resample())
        self.assertVecAlmostEqual(pf.weights, [0.25] * 4)
        self.assertGreaterEqual(pf.particles.count((2, 1, 0)), 3)

    def test_estimate(self):
        pf = L.ParticleFilter(ROOM, 2, random.Random(1))
        pf.particles = [(1.0, 1.0, math.radians(179)), (3.0, 2.0, math.radians(-179))]
        pf.weights = [0.5, 0.5]
        x, y, th, spread = pf.estimate()
        self.assertVecAlmostEqual((x, y, spread), (2.0, 1.5, math.sqrt(1.25)))
        self.assertAlmostEqual(abs(th), math.pi, places=6, msg="average headings with sin and cos")
        pf.weights = [1.0, 0.0]
        self.assertVecAlmostEqual(pf.estimate(), (1.0, 1.0, math.radians(179), 0.0))

    def test_tracking_on_the_demo_map(self):
        m, rng = demo_map(), random.Random(7)
        pose = [1.0, 1.5, 0.0]
        pf = L.ParticleFilter(m, 150, rng, sigma=0.4, max_range=6.0)
        pf.particles = [(pose[0] + rng.gauss(0, 0.15), pose[1] + rng.gauss(0, 0.15), rng.gauss(0, 0.05)) for _ in range(150)]
        for _ in range(15):
            pose[0] += 0.2
            pf.predict(0.2, 0.0, 0.03, 0.02)
            pf.update(lidar_scan(m, pose, 12, 6.0, noise=0.03, rng=rng))
            pf.resample()
        x, y, th, spread = pf.estimate()
        self.assertLess(math.hypot(x - pose[0], y - pose[1]), 0.25, "the filter lost a robot it started near")


class Task05_Bresenham(Close):
    """Task 5 - bresenham (lesson 2)"""

    def test_examples(self):
        self.assertEqual(L.bresenham(0, 0, 6, 2), [(0, 0), (1, 0), (2, 1), (3, 1), (4, 1), (5, 2), (6, 2)])
        self.assertEqual(L.bresenham(2, 2, 2, 2), [(2, 2)])

    def test_all_directions(self):
        self.assertEqual(L.bresenham(3, 0, 0, 0), [(3, 0), (2, 0), (1, 0), (0, 0)])
        self.assertEqual(L.bresenham(0, 3, 0, 0), [(0, 3), (0, 2), (0, 1), (0, 0)])
        self.assertEqual(L.bresenham(0, 0, -3, -3), [(0, 0), (-1, -1), (-2, -2), (-3, -3)])
        cells = L.bresenham(1, 7, 4, -2)
        self.assertEqual(cells[0], (1, 7))
        self.assertEqual(cells[-1], (4, -2))
        self.assertEqual(len(cells), 10)
        for (c0, r0), (c1, r1) in zip(cells, cells[1:]):
            self.assertLessEqual(max(abs(c1 - c0), abs(r1 - r0)), 1, "cells must touch")


class Task06_OccupancyGrid(Close):
    """Task 6 - OccupancyGrid (lesson 2)"""

    def test_starts_unknown(self):
        g = L.OccupancyGrid(4, 3, 0.5)
        self.assertEqual(len(g.L), 3)
        self.assertEqual(len(g.L[0]), 4)
        self.assertAlmostEqual(g.probability(2, 1), 0.5)
        self.assertEqual(g.cell_of(1.2, 0.4), (2, 0))
        self.assertEqual(g.to_strings(), ["????"] * 3)

    def test_update_ray(self):
        g = L.OccupancyGrid(6, 2, 1.0)
        g.update_ray(0.5, 0.5, 4.5, 0.5, True)
        self.assertVecAlmostEqual(g.L[0], [L.logodds(0.4)] * 4 + [L.logodds(0.7), 0.0])
        self.assertVecAlmostEqual(g.L[1], [0.0] * 6)
        g.update_ray(0.5, 1.5, 3.5, 1.5, False)
        self.assertVecAlmostEqual(g.L[1], [L.logodds(0.4)] * 4 + [0.0, 0.0])
        self.assertAlmostEqual(g.probability(4, 0), 0.7)

    def test_clamp_and_bounds(self):
        g = L.OccupancyGrid(3, 1, 1.0, clamp=2.0)
        for _ in range(20):
            g.update_ray(0.5, 0.5, 2.5, 0.5, True)
        self.assertVecAlmostEqual(g.L[0], [-2.0, -2.0, 2.0])
        g.update_ray(0.5, 0.5, 9.5, 0.5, True)          # end point outside the grid: no error
        self.assertEqual(g.to_strings(), ["..#"])

    def test_maps_a_room(self):
        g = L.OccupancyGrid(ROOM.width, ROOM.height, ROOM.res)
        for pose in [(1.2, 1.3, 0.0), (3.6, 2.2, 1.0), (2.2, 0.8, 2.0), (4.0, 0.8, -1.0)]:
            g.update_scan(pose, lidar_scan(ROOM, pose, 90, 6.0), 6.0)
        rows, truth = g.to_strings(), ROOM.to_strings()
        right = wrong = 0
        for r_got, r_true in zip(rows, truth):
            for a, b in zip(r_got, r_true):
                if a == "?":
                    continue
                right += a == b
                wrong += a != b
        self.assertEqual(wrong, 0, "map:\n%s" % "\n".join(rows))
        self.assertGreater(right, 45, "too few cells mapped:\n%s" % "\n".join(rows))
        self.assertEqual(rows[3][5], "#", "the pillar in the middle should be mapped")

    def test_max_range_is_not_a_hit(self):
        g = L.OccupancyGrid(10, 1, 1.0)
        g.update_scan((0.5, 0.5, 0.0), [(0.0, 4.0)], 4.0)
        self.assertNotIn("#", g.to_strings()[0])
        self.assertLess(g.L[0][3], 0.0)


class Task07_PoseGraph(Close):
    """Task 7 - optimize_pose_graph (lesson 3)"""

    def test_consistent_chain(self):
        edges = [(0, 1, 1.0, 0.0, 1.0), (1, 2, 0.0, 2.0, 1.0)]
        out = L.optimize_pose_graph([(0, 0), (0, 0), (0, 0)], edges)
        for got, want in zip(out, [(0, 0), (1, 0), (1, 2)]):
            self.assertVecAlmostEqual(got, want)

    def test_weighted_average(self):
        out = L.optimize_pose_graph([(0, 0), (5, 5)], [(0, 1, 1.0, 0.0, 1.0), (0, 1, 2.0, 0.0, 3.0)])
        self.assertVecAlmostEqual(out[1], (1.75, 0.0))
        self.assertVecAlmostEqual(out[0], (0.0, 0.0))

    def test_reverse_edges_and_no_edges(self):
        poses = [(0, 0), (9, 9), (4, 4)]
        out = L.optimize_pose_graph(poses, [(1, 0, -1.0, -1.0, 1.0)])
        self.assertVecAlmostEqual(out[1], (1.0, 1.0))
        self.assertVecAlmostEqual(out[2], (4.0, 4.0))
        self.assertEqual(poses, [(0, 0), (9, 9), (4, 4)], "do not change the input")

    def test_loop_closure_fixes_drift(self):
        true = [(0.0, 0.0), (1.0, 0.0), (2.0, 0.0), (2.0, 1.0), (2.0, 2.0), (1.0, 2.0), (0.0, 2.0), (0.0, 1.0), (0.0, 0.0)]
        bias = (0.05, 0.04)
        odo = [(true[k + 1][0] - true[k][0] + bias[0], true[k + 1][1] - true[k][1] + bias[1]) for k in range(8)]
        est = [(0.0, 0.0)]
        for dx, dy in odo:
            est.append((est[-1][0] + dx, est[-1][1] + dy))
        edges = [(k, k + 1, dx, dy, 1.0) for k, (dx, dy) in enumerate(odo)] + [(0, 8, 0.0, 0.0, 10.0)]
        out = L.optimize_pose_graph(est, edges)

        def err(ps):
            return sum(math.hypot(p[0] - t[0], p[1] - t[1]) for p, t in zip(ps, true)) / len(true)
        self.assertLess(err(out), err(est) / 2)
        self.assertLess(math.hypot(*out[8]), 0.1)
