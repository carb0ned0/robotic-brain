import math
import unittest

import controller as C


def mass(controller, setpoint=1.0, load=0.5, seconds=6.0, dt=0.01, limit=None):
    """The lesson's plant: a mass with friction and a constant load. Returns (times, positions, commands)."""
    pos = vel = 0.0
    ts, ys, us = [], [], []
    for k in range(int(round(seconds / dt))):
        u = controller.update(setpoint, pos)
        if limit is not None:
            u = max(-limit, min(limit, u))
        vel += (u - load - 4.0 * vel) * dt
        pos += vel * dt
        ts.append((k + 1) * dt)
        ys.append(pos)
        us.append(u)
    return ts, ys, us


class Task01_PController(unittest.TestCase):
    """Task 1 - PController (lesson 1)"""

    def test_values(self):
        c = C.PController(2.0)
        self.assertEqual(c.kp, 2.0)
        self.assertAlmostEqual(c.update(1.0, 0.25), 1.5)
        self.assertAlmostEqual(c.update(1.0, 1.5), -1.0)
        self.assertAlmostEqual(c.update(-2.0, 0.0), -4.0)

    def test_steady_state_error(self):
        _t, ys, _u = mass(C.PController(10.0), seconds=10.0)
        self.assertAlmostEqual(1.0 - ys[-1], 0.05, places=3, msg="P control should leave an error of load / Kp")


class Task02_StepMetrics(unittest.TestCase):
    """Task 2 - step_metrics (lesson 1)"""

    def test_docstring_example(self):
        m = C.step_metrics([0, 1, 2, 3, 4, 5], [0, 0.5, 0.95, 1.1, 1.01, 1.0], 1.0)
        self.assertEqual(set(m), {"rise_time", "overshoot", "settling_time", "steady_state_error"})
        self.assertAlmostEqual(m["rise_time"], 1)
        self.assertAlmostEqual(m["overshoot"], 10.0)
        self.assertAlmostEqual(m["settling_time"], 4)
        self.assertAlmostEqual(m["steady_state_error"], 0.0)

    def test_never_arrives(self):
        m = C.step_metrics([0, 1, 2, 3], [0, 0.3, 0.5, 0.6], 1.0)
        self.assertIsNone(m["rise_time"])
        self.assertEqual(m["overshoot"], 0.0)
        self.assertIsNone(m["settling_time"])
        self.assertAlmostEqual(m["steady_state_error"], 0.4)

    def test_downward_step_with_start(self):
        # from 2.0 down to 1.0: fractions 0, 0.2, 0.95, 1.05, 1.0
        m = C.step_metrics([0, 1, 2, 3, 4], [2.0, 1.8, 1.05, 0.95, 1.0], 1.0, start=2.0)
        self.assertAlmostEqual(m["rise_time"], 1)
        self.assertAlmostEqual(m["overshoot"], 5.0)
        self.assertAlmostEqual(m["settling_time"], 4)

    def test_already_settled(self):
        m = C.step_metrics([0, 1, 2], [1.0, 1.0, 1.0], 1.0, start=0.0)
        self.assertEqual(m["settling_time"], 0)


class Task03_PID(unittest.TestCase):
    """Task 3 - PID (lesson 2)"""

    def test_docstring_example(self):
        pid = C.PID(2.0, 1.0, 0.5, 0.1)
        self.assertAlmostEqual(pid.update(1.0, 0.0), 2.1)
        self.assertAlmostEqual(pid.update(1.0, 0.2), 0.78)

    def test_each_term(self):
        p = C.PID(3.0, 0.0, 0.0, 0.1)
        self.assertAlmostEqual(p.update(2.0, 1.0), 3.0)
        i = C.PID(0.0, 2.0, 0.0, 0.5)
        self.assertAlmostEqual(i.update(1.0, 0.0), 1.0)
        self.assertAlmostEqual(i.update(1.0, 0.0), 2.0)
        self.assertAlmostEqual(i.integral, 1.0)
        d = C.PID(0.0, 0.0, 1.0, 0.1)
        self.assertAlmostEqual(d.update(1.0, 0.0), 0.0, msg="no derivative on the first call")
        self.assertAlmostEqual(d.update(1.0, 0.5), -5.0)

    def test_reset(self):
        pid = C.PID(1.0, 1.0, 1.0, 0.1)
        pid.update(1.0, 0.0)
        pid.update(1.0, 0.5)
        pid.reset()
        self.assertEqual(pid.integral, 0.0)
        self.assertAlmostEqual(pid.update(1.0, 0.0), 1.0 + 0.1, msg="after reset: fresh integral, no derivative")

    def test_removes_steady_state_error(self):
        _t, ys, _u = mass(C.PID(30, 40, 6, 0.01))
        self.assertAlmostEqual(ys[-1], 1.0, places=3)


class Task04_RobustPID(unittest.TestCase):
    """Task 4 - RobustPID (lesson 3)"""

    def test_docstring_example(self):
        pid = C.RobustPID(1.0, 1.0, 0.0, 0.1, out_min=-1, out_max=1)
        self.assertEqual(pid.update(5.0, 0.0), 1)
        self.assertEqual(pid.integral, 0.0)

    def test_integrates_when_not_saturated(self):
        pid = C.RobustPID(1.0, 1.0, 0.0, 0.1, out_min=-10, out_max=10)
        self.assertAlmostEqual(pid.update(2.0, 0.0), 2.2)
        self.assertAlmostEqual(pid.integral, 0.2)

    def test_unwinds_when_error_reverses(self):
        pid = C.RobustPID(1.0, 1.0, 0.0, 0.1, out_min=-1, out_max=1)
        pid.integral = 30.0                    # wound up earlier
        u = pid.update(1.0, 1.5)               # error -0.5, output still clipped high
        self.assertEqual(u, 1)
        self.assertAlmostEqual(pid.integral, 29.95, msg="an error pulling back out of saturation must integrate")

    def test_no_derivative_kick(self):
        pid = C.RobustPID(0.0, 0.0, 2.0, 0.01)
        pid.update(0.0, 0.0)
        self.assertAlmostEqual(pid.update(1.0, 0.0), 0.0, msg="a setpoint jump must not kick the D term")
        self.assertAlmostEqual(pid.update(1.0, 0.01), -2.0)

    def test_filter(self):
        pid = C.RobustPID(0.0, 0.0, 1.0, 0.1, d_alpha=0.5)
        pid.update(0.0, 0.0)
        self.assertAlmostEqual(pid.update(0.0, 0.1), -0.5)     # raw -1, filtered halfway
        self.assertAlmostEqual(pid.update(0.0, 0.2), -0.75)
        pid.reset()
        self.assertEqual((pid.integral, pid.d), (0.0, 0.0))

    def test_windup_overshoot(self):
        def run(pid):                          # the lesson's saturated plant: command limited to +-1
            pos = vel = peak = 0.0
            for _ in range(800):
                u = max(-1.0, min(1.0, pid.update(5.0, pos)))
                vel += (4.0 * u - 2.0 * vel) * 0.01
                pos += vel * 0.01
                peak = max(peak, pos)
            return [peak]
        plain = run(C.PID(2.0, 1.5, 1.0, 0.01))
        good = run(C.RobustPID(2.0, 1.5, 1.0, 0.01, -1.0, 1.0))
        self.assertGreater(max(plain), 5.5)
        self.assertLess(max(good), max(plain) - 0.5, "anti-windup should cut the overshoot")


class Task05_Twiddle(unittest.TestCase):
    """Task 5 - twiddle (lesson 3)"""

    def test_quadratic(self):
        g, best = C.twiddle(lambda g: (g[0] - 3) ** 2 + (g[1] - 1) ** 2, [0.0, 0.0], [1.0, 1.0])
        self.assertAlmostEqual(g[0], 3.0, places=2)
        self.assertAlmostEqual(g[1], 1.0, places=2)
        self.assertLess(best, 1e-4)

    def test_no_side_effects_and_non_negative(self):
        start, deltas = [2.0], [1.0]
        g, best = C.twiddle(lambda g: (g[0] + 5) ** 2, start, deltas)
        self.assertEqual((start, deltas), ([2.0], [1.0]))
        self.assertGreaterEqual(g[0], 0.0, "gains must never go negative")
        self.assertAlmostEqual(best, (g[0] + 5) ** 2)

    def test_round_limit(self):
        calls = []

        def cost(g):
            calls.append(1)
            return -g[0]                       # always better to go up: it never stops by itself
        C.twiddle(cost, [0.0], [1.0], max_rounds=5)
        self.assertLessEqual(len(calls), 1 + 5 * 2)


class Task06_CrossTrack(unittest.TestCase):
    """Task 6 - cross_track_error (lesson 4)"""

    def test_examples(self):
        path = [(0, 0), (4, 0), (4, 3)]
        for (x, y), want in [((2, 0.5), (0.5, 0)), ((2, -0.25), (-0.25, 0)), ((4.5, 1.5), (-0.5, 1)),
                             ((3.5, 2.0), (0.5, 1)), ((5, 1), (-1.0, 1))]:
            cte, i = C.cross_track_error(path, x, y)
            self.assertAlmostEqual(cte, want[0], msg="point %r" % ((x, y),))
            self.assertEqual(i, want[1], "point %r" % ((x, y),))

    def test_on_the_path(self):
        cte, i = C.cross_track_error([(0, 0), (1, 1), (2, 0)], 0.5, 0.5)
        self.assertAlmostEqual(cte, 0.0)

    def test_beyond_the_end(self):
        cte, i = C.cross_track_error([(0, 0), (1, 0)], 2.0, 1.0)
        self.assertAlmostEqual(cte, math.sqrt(2))


class Task07_Lookahead(unittest.TestCase):
    """Task 7 - lookahead_point (lesson 4)"""

    def test_examples(self):
        path = [(0, 0), (4, 0), (4, 3)]
        p, i = C.lookahead_point(path, 1, 0, 1.0)
        self.assertEqual(i, 0)
        self.assertAlmostEqual(p[0], 2.0)
        self.assertAlmostEqual(p[1], 0.0)
        p, i = C.lookahead_point(path, 3.5, 0, 1.0)
        self.assertEqual(i, 1)
        self.assertAlmostEqual(p[0], 4.0)
        self.assertAlmostEqual(p[1], math.sqrt(0.75))
        p, i = C.lookahead_point(path, 10, 10, 1.0)
        self.assertEqual((tuple(p), i), ((4, 3), 1))

    def test_start_index(self):
        loop = [(0, 0), (2, 0), (2, 2), (0, 2), (0, 0.1)]
        p, i = C.lookahead_point(loop, 0.5, 0.0, 1.0)
        self.assertEqual(i, 0)
        self.assertAlmostEqual(p[0], 1.5)
        # from segment 2 on, the only crossing ahead along the path lies past its end: return the end
        p, i = C.lookahead_point(loop, 0.5, 0.0, 1.0, start=2)
        self.assertEqual((tuple(p), i), ((0, 0.1), 3), "searching from segment 2 must ignore earlier segments")
        p, i = C.lookahead_point(loop, 0.2, 1.8, 1.0, start=2)
        self.assertEqual(i, 3)
        self.assertAlmostEqual(math.hypot(p[0] - 0.2, p[1] - 1.8), 1.0)

    def test_point_is_at_lookahead_distance(self):
        path = [(0, 0), (1, 0.5), (2, 0.2), (3, 1.0)]
        p, i = C.lookahead_point(path, 0.4, 0.1, 0.8)
        self.assertAlmostEqual(math.hypot(p[0] - 0.4, p[1] - 0.1), 0.8)


class Task08_PurePursuit(unittest.TestCase):
    """Task 8 - pure_pursuit (lesson 4)"""

    def test_examples(self):
        v, w = C.pure_pursuit((0, 0, 0), (1.0, 0.2), 0.5)
        self.assertEqual(v, 0.5)
        self.assertAlmostEqual(w, 0.5 * 2 * 0.2 / 1.04)
        v, w = C.pure_pursuit((1, 1, math.pi / 2), (1, 2), 0.3)
        self.assertAlmostEqual(w, 0.0)
        v, w = C.pure_pursuit((0, 0, 0), (1.0, -0.2), 0.5)
        self.assertLess(w, 0, "a target to the right means turning right")

    def test_rotated_robot(self):
        # facing +y; a target at (-1, 1) is ahead-left: x_R = 1, y_R = 1
        v, w = C.pure_pursuit((0, 0, math.pi / 2), (-1, 1), 1.0)
        self.assertAlmostEqual(w, 1.0)

    def test_on_robot(self):
        self.assertEqual(C.pure_pursuit((2, 3, 1.0), (2, 3), 0.4), (0.4, 0.0))

    def test_follows_a_circle(self):
        # chasing points on a circle of radius 1 that the robot starts on: omega = v / R
        v, w = C.pure_pursuit((1, 0, math.pi / 2), (math.cos(0.5), math.sin(0.5)), 0.4)
        self.assertAlmostEqual(w, 0.4, places=6)
