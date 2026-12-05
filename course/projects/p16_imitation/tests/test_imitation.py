"""Tests for Project 16. Run them with:  python3 check.py p16"""
import math
import random
import unittest

import imitation as I
import minros as M
from robolib.imitsim import scan, expert_action, start_pose, step, box


class Task01_Demos(unittest.TestCase):
    """Task 1 - record_demos (lesson 1)"""

    def test_shape(self):
        d = I.record_demos(2, steps=7)
        self.assertEqual(len(d), 14)
        for ranges, action in d:
            self.assertEqual(len(ranges), 5)
            self.assertIsInstance(action, float)

    def test_first_pair_is_the_expert_at_the_start(self):
        rng = random.Random(3)
        pose = start_pose(rng, 0.5)
        pose = (pose[0], pose[1] + 0.5, pose[2])
        ranges, action = I.record_demos(1, steps=3, seed=3, spread=0.5, lane=0.5)[0]
        self.assertEqual([round(r, 9) for r in ranges], [round(r, 9) for r in scan(pose)])
        self.assertAlmostEqual(action, expert_action(pose, 0.5))

    def test_clean_labels_with_injection(self):
        # with noise injection the robot wanders, but every label is still the expert's clean action
        clean = I.record_demos(1, steps=40, seed=1)
        noisy = I.record_demos(1, steps=40, seed=1, inject=0.6)
        self.assertNotEqual([round(a, 6) for _, a in clean], [round(a, 6) for _, a in noisy])
        rng = random.Random(1)
        pose = start_pose(rng, 0.0)
        for ranges, action in noisy[:10]:
            self.assertAlmostEqual(action, expert_action(pose, 0.0))
            pose = step(pose, action + rng.gauss(0, 0.6))


class Task02_Fit(unittest.TestCase):
    """Task 2 - features, fit_linear and train_bc (lesson 1)"""

    def test_features(self):
        self.assertEqual(I.features([1, 2, 4, 2, 1]), [1.0, 1, 2, 4, 2, 1, 1.0, 0.5, 0.25, 0.5, 1.0])
        self.assertEqual(I.features([0, 1, 1, 1, 1])[6], 20.0)

    def test_least_squares(self):
        w = I.fit_linear([[1, 0], [1, 1], [1, 2]], [1, 3, 5], lam=0)
        self.assertAlmostEqual(w[0], 1.0, places=6)
        self.assertAlmostEqual(w[1], 2.0, places=6)

    def test_ridge_does_not_penalise_bias(self):
        w = I.fit_linear([[1, 0], [1, 0], [1, 0]], [4, 4, 4], lam=10.0)
        self.assertAlmostEqual(w[0], 4.0, places=6)
        self.assertAlmostEqual(w[1], 0.0, places=6)
        w = I.fit_linear([[1, 1], [1, -1]], [2, -2], lam=2.0)    # A = [[2,0],[0,4]], b = [0,4]
        self.assertAlmostEqual(w[1], 1.0, places=6)

    def test_train_bc(self):
        data = [([1, 1, 1, 1, 1], 0.5), ([2, 2, 2, 2, 2], 0.5), ([1, 2, 3, 2, 1], 0.5)]
        pol = I.train_bc(data, lam=0.01)
        self.assertIsInstance(pol, I.LinearPolicy)
        self.assertAlmostEqual(pol([1, 1, 1, 1, 1]), 0.5, places=3)


class Task03_Rollout(unittest.TestCase):
    """Task 3 - rollout and evaluate (lesson 1)"""

    def test_straight_into_wall(self):
        r = I.rollout(lambda ranges: 0.0, seed=0, steps=400, motor_noise=0.0, spread=0.0)
        self.assertTrue(r["crashed"])
        self.assertEqual(len(r["poses"]), r["steps"] + 1)
        self.assertAlmostEqual(r["distance"], r["steps"] * 0.06)
        self.assertLess(r["steps"], 400)

    def test_start_and_noise(self):
        rng = random.Random(5)
        pose = start_pose(rng, 1.0)
        r = I.rollout(lambda ranges: 0.0, seed=5, steps=3, motor_noise=0.3)
        self.assertEqual(r["poses"][0], pose)
        self.assertEqual(r["poses"][1], step(pose, 0.0, rng, 0.3))
        self.assertFalse(r["crashed"])
        self.assertEqual(r["steps"], 3)

    def test_good_policy_survives(self):
        d = I.record_demos(4, inject=0.5)
        r = I.rollout(I.train_bc(d), seed=0, steps=300)
        self.assertFalse(r["crashed"])
        self.assertLess(r["mean_error"], 0.15)

    def test_evaluate(self):
        ev = I.evaluate(lambda ranges: 0.0, runs=3, seed=0, steps=50, motor_noise=0.0)
        self.assertEqual(set(ev), {"crash_rate", "mean_steps", "mean_error"})
        rs = [I.rollout(lambda ranges: 0.0, s, steps=50, motor_noise=0.0) for s in range(3)]
        self.assertAlmostEqual(ev["mean_steps"], sum(r["steps"] for r in rs) / 3)
        self.assertAlmostEqual(ev["crash_rate"], sum(r["crashed"] for r in rs) / 3)


class Task04_DAgger(unittest.TestCase):
    """Task 4 - dagger (lesson 1)"""

    def test_sizes_and_copy(self):
        d = I.record_demos(2, steps=100)
        n = len(d)
        pol, sizes = I.dagger(d, iterations=2, rollouts=1, steps=50)
        self.assertEqual(len(d), n, "dagger must not change the caller's list")
        self.assertEqual(len(sizes), 2)
        self.assertGreater(sizes[0], n)
        self.assertGreater(sizes[1], sizes[0])
        self.assertLessEqual(sizes[0], n + 51)

    def test_dagger_fixes_cloning(self):
        d = I.record_demos(4)
        bc = I.evaluate(I.train_bc(d), runs=5)
        pol, _ = I.dagger(d)
        dg = I.evaluate(pol, runs=5)
        self.assertGreater(bc["crash_rate"], 0.5)
        self.assertEqual(dg["crash_rate"], 0.0)


class Task05_Encode(unittest.TestCase):
    """Task 5 - encode_instruction (lesson 2)"""

    def test_examples(self):
        self.assertEqual(I.encode_instruction("Keep LEFT, keep going"), [2.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0])
        self.assertEqual(I.encode_instruction("stay in the middle"), [0.0, 1.0, 0.0, 0.0, 1.0, 1.0, 1.0, 0.0])
        self.assertEqual(I.encode_instruction("drive fast!"), [0.0] * 8)
        self.assertEqual(I.encode_instruction("right-right", vocab=["right"]), [2.0])


class Task06_Conditioned(unittest.TestCase):
    """Task 6 - conditioned_features and train_conditioned (lesson 2)"""

    def test_features(self):
        f = I.conditioned_features([1, 2, 4, 2, 1], "keep left")
        self.assertEqual(len(f), 19)
        self.assertEqual(f[:11], I.features([1, 2, 4, 2, 1]))
        self.assertEqual(f[11:], I.encode_instruction("keep left"))

    def test_lanes(self):
        sets = {text: I.record_demos(3, seed=i, spread=0.3, inject=0.5, lane=I.LANES[lane])
                for i, (text, lane) in enumerate(I.INSTRUCTIONS.items())}
        w = I.train_conditioned(sets)
        self.assertEqual(len(w), 19)
        for text, lane in I.INSTRUCTIONS.items():
            r = I.rollout(I.instructed_policy(w, text), seed=1, steps=300, lane=I.LANES[lane])
            self.assertFalse(r["crashed"], text)
            self.assertLess(r["mean_error"], 0.2, text)


class Task07_CheckProgram(unittest.TestCase):
    """Task 7 - check_program (lesson 3)"""
    SK = {"drive", "stop", "say"}

    def test_clean(self):
        self.assertEqual(I.check_program("for i in range(2):\n    drive('left', 3)\nstop()", self.SK), [])

    def test_examples(self):
        self.assertEqual(I.check_program("import os\ndrive('left', 2)", self.SK), ["line 1: imports are not allowed"])
        self.assertEqual(I.check_program("drive('left'", self.SK), ["line 1: syntax error"])
        self.assertEqual(I.check_program("x = 1\nfly(3)", self.SK), ["line 2: call to 'fly' is not allowed"])
        self.assertEqual(I.check_program("print(len([1]))", self.SK), ["line 1: call to 'print' is not allowed"])

    def test_many(self):
        src = "while True:\n    drive('left', 1)\nopen('x').read()\nfor c in 'ab':\n    say(c)\nf = lambda: 1\n"
        self.assertEqual(I.check_program(src, self.SK), [
            "line 1: while loops are not allowed",
            "line 3: attribute access is not allowed",
            "line 3: call to 'open' is not allowed",
            "line 3: only direct calls are allowed",
            "line 4: for loops must use range()",
            "line 6: defining functions or classes is not allowed",
        ])

    def test_run_program(self):
        log = []
        calls = I.run_program("for i in range(3):\n    say(i)", {"say": log.append})
        self.assertEqual(calls, [("say", (0,)), ("say", (1,)), ("say", (2,))])
        with self.assertRaises(ValueError):
            I.run_program("import os", {"say": log.append})


class Task08_Bus(unittest.TestCase):
    """Task 8 - Bus (lesson 4)"""

    def test_publish_subscribe(self):
        bus, got = M.Bus(), []
        bus.subscribe("/a", lambda m: got.append(("first", m)))
        bus.subscribe("/a", lambda m: got.append(("second", m)))
        bus.subscribe("/b", lambda m: got.append(("b", m)))
        bus.publish("/a", 1)
        bus.publish("/c", 2)
        self.assertEqual(got, [("first", 1), ("second", 1)])
        self.assertEqual(bus.last, {"/a": 1, "/c": 2})
        self.assertEqual(bus.counts, {"/a": 1, "/c": 1})
        self.assertEqual(bus.topics(), ["/a", "/b", "/c"])

    def test_chain(self):
        bus, got = M.Bus(), []
        bus.subscribe("/in", lambda m: bus.publish("/out", m * 2))
        bus.subscribe("/out", got.append)
        bus.publish("/in", 5)
        self.assertEqual(got, [10])


class Task09_Executor(unittest.TestCase):
    """Task 9 - Executor (lesson 4)"""

    def test_timers(self):
        ex, log = M.Executor(), []
        ex.add_timer(0.5, lambda t: log.append(("slow", round(t, 6))))
        ex.add_timer(0.25, lambda t: log.append(("fast", round(t, 6))))
        ex.spin(1.0)
        self.assertEqual(log, [("slow", 0.0), ("fast", 0.0), ("fast", 0.25), ("slow", 0.5), ("fast", 0.5), ("fast", 0.75)])
        self.assertAlmostEqual(ex.time, 1.0)

    def test_resume_and_clock(self):
        ex, seen = M.Executor(), []
        ex.add_timer(0.1, lambda t: seen.append(round(ex.time, 6)))
        ex.spin(0.25)
        ex.spin(0.25)
        self.assertEqual(seen, [0.0, 0.1, 0.2, 0.3, 0.4])
        self.assertAlmostEqual(ex.time, 0.5)
        ex.add_timer(1.0, lambda t: seen.append(("late", round(t, 6))))
        ex.spin(0.05)
        self.assertEqual(seen[-1], ("late", 0.5))


class Task10_SafetyGate(unittest.TestCase):
    """Task 10 - SafetyGate (lesson 4)"""

    def make(self):
        bus, ex = M.Bus(), M.Executor()
        out = []
        bus.subscribe("/cmd_vel", out.append)
        gate = M.SafetyGate(bus, ex, stop_distance=0.4, timeout=0.5)
        return bus, ex, gate, out

    def test_timeout_and_pass(self):
        bus, ex, gate, out = self.make()
        ex.spin(0.05)                      # tick at 0.0: no command yet
        self.assertEqual(out, [(0.0, 0.0)])
        self.assertEqual(gate.stops["timeout"], 1)
        bus.publish("/scan", [2, 2, 2, 2, 2])
        bus.publish("/cmd_vel_raw", (0.6, 0.3))
        ex.spin(0.1)                       # tick at 0.1
        self.assertEqual(out[-1], (0.6, 0.3))
        ex.spin(0.6)                       # ticks at 0.2 ... 0.7: the command arrived at 0.05
        self.assertEqual(out[-1], (0.0, 0.0))
        self.assertGreaterEqual(gate.stops["timeout"], 2)

    def test_obstacle(self):
        bus, ex, gate, out = self.make()
        bus.publish("/cmd_vel_raw", (0.6, 0.0))
        bus.publish("/scan", [0.1, 2, 2, 2, 0.1])     # side ranges do not matter
        ex.spin(0.05)
        self.assertEqual(out[-1], (0.6, 0.0))
        bus.publish("/scan", [2, 2, 0.3, 2, 2])
        ex.spin(0.1)
        self.assertEqual(out[-1], (0.0, 0.0))
        self.assertEqual(gate.stops["obstacle"], 1)

    def test_stops_robot_before_box(self):
        bus, ex = M.Bus(), M.Executor()
        sim = M.SimNode(bus, ex, (3.0, 1.0, 0.0), obstacles=box(5.0, 0.6, 5.4, 1.4))
        M.PolicyNode(bus, lambda r: 0.0)
        gate = M.SafetyGate(bus, ex)
        ex.spin(10.0)
        self.assertFalse(sim.crashed)
        self.assertGreater(gate.stops["obstacle"], 10)
        self.assertGreater(sim.pose[0], 4.3)


if __name__ == "__main__":
    unittest.main()
