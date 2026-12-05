"""Tests for Project 17, the capstone. Run them with:  python3 check.py p17"""
import math
import unittest

import brain as B
from robolib.rover import (PLACES, ITEMS, LANDMARKS, SCENARIOS, RoverWorld, planning_grid, cell_of,
                           make_world)


def free(grid, pt):
    c, r = cell_of(*pt)
    return not grid[r][c]


class Task01_Parse(unittest.TestCase):
    """Task 1 - parse_command (lesson 1)"""

    def test_single_delivery(self):
        self.assertEqual(B.parse_command("Bring the red tote to dock A"),
                         [[{"type": "deliver", "item": "red tote", "from": None, "to": "dock A"}]])

    def test_groups_and_any_order(self):
        g = B.parse_command("Please bring the blue bin to packing and the spare motor to Dock B, then charge")
        self.assertEqual(len(g), 2)
        self.assertEqual([j["item"] for j in g[0]], ["blue bin", "spare motor"])
        self.assertEqual(g[0][1]["to"], "dock B")
        self.assertEqual(g[1], [{"type": "charge"}])

    def test_goto_from_and_commas(self):
        g = B.parse_command("move the cable reel from shelf D2 to shelf A2, go to the charger then head to packing")
        self.assertEqual(g[0][0], {"type": "deliver", "item": "cable reel", "from": "shelf D2", "to": "shelf A2"})
        self.assertEqual(g[0][1], {"type": "goto", "place": "charger"})
        self.assertEqual(g[1], [{"type": "goto", "place": "packing"}])
        self.assertEqual(B.parse_command("go recharge"), [[{"type": "charge"}]])

    def test_questions(self):
        with self.assertRaises(B.CommandError) as e:
            B.parse_command("bring the red tote to dock C")
        self.assertTrue(str(e.exception).startswith("I don't know a place called 'dock c'. Known places: charger, "))
        with self.assertRaises(B.CommandError) as e:
            B.parse_command("bring the green crate to dock A")
        self.assertIn("an item called 'green crate'", str(e.exception))
        with self.assertRaises(B.CommandError) as e:
            B.parse_command("dance")
        self.assertEqual(str(e.exception), "Sorry, I did not understand 'dance'. Try: bring the red tote to dock A.")


class Task02_PlanPath(unittest.TestCase):
    """Task 2 - plan_path (lesson 1)"""

    def test_straight_aisle(self):
        self.assertEqual(B.plan_path(planning_grid(), PLACES["shelf D1"], PLACES["shelf D2"]),
                         [(8.85, 2.2), (8.85, 6.0)])

    def test_exact_ends_and_free_corners(self):
        grid = planning_grid()
        p = B.plan_path(grid, PLACES["charger"], PLACES["dock B"])
        self.assertEqual(p[0], PLACES["charger"])
        self.assertEqual(p[-1], PLACES["dock B"])
        for pt in p[1:-1]:
            self.assertTrue(free(grid, pt), pt)
        for a, b in zip(p, p[1:]):                       # straighten: no three points on one line
            self.assertGreater(math.dist(a, b), 0.05)
        self.assertLess(B.path_length(p), 9.5)

    def test_start_inside_inflation(self):
        p = B.plan_path(planning_grid(), (3.85, 2.0), PLACES["shelf A1"])   # 0.35 m from a shelf: an inflated cell
        self.assertIsNotNone(p)
        self.assertEqual(p[0], (3.85, 2.0))

    def test_no_path(self):
        wall = {(c, r) for r in range(40) for c in (29, 30)}           # a wall across the whole warehouse
        self.assertIsNone(B.plan_path(planning_grid(wall), PLACES["charger"], PLACES["packing"]))


class Task03_Mission(unittest.TestCase):
    """Task 3 - plan_mission (lesson 1)"""

    def setUp(self):
        self.grid = planning_grid()

    def test_delivery_legs(self):
        legs = B.plan_mission(B.parse_command("bring the red tote to dock A"), "charger", ITEMS, 100.0, self.grid)
        self.assertEqual(legs, [{"to": "shelf A1", "action": "pick", "item": "red tote"},
                                {"to": "dock A", "action": "place", "item": "red tote"}])

    def test_best_order_inside_a_group(self):
        g = B.parse_command("bring the label roll to dock A and the red tote to packing")
        legs = B.plan_mission(g, "charger", ITEMS, 100.0, self.grid)
        self.assertEqual([l["to"] for l in legs], ["shelf A1", "packing", "packing", "dock A"])

    def test_groups_keep_their_order(self):
        g = B.parse_command("bring the label roll to dock A, then bring the red tote to packing")
        legs = B.plan_mission(g, "charger", ITEMS, 100.0, self.grid)
        self.assertEqual([l["to"] for l in legs], ["packing", "dock A", "shelf A1", "packing"])

    def test_from_goto_and_charge(self):
        g = B.parse_command("take the blue bin from dock B to packing then go to dock A then charge")
        legs = B.plan_mission(g, "charger", ITEMS, 100.0, self.grid)
        self.assertEqual(legs[0], {"to": "dock B", "action": "pick", "item": "blue bin"})
        self.assertEqual(legs[2], {"to": "dock A", "action": None, "item": None})
        self.assertEqual(legs[3], {"to": "charger", "action": "charge", "item": None})

    def test_battery_reserve(self):
        g = B.parse_command("bring the label roll to dock B")        # about 23 m: 18.7 % of battery
        self.assertEqual(B.plan_mission(g, "charger", ITEMS, 40.0, self.grid)[0]["action"], "pick")
        legs = B.plan_mission(g, "charger", ITEMS, 30.0, self.grid)
        self.assertEqual(legs[0], {"to": "charger", "action": "charge", "item": None})
        self.assertEqual(len(legs), 3)


class Task04_Predict(unittest.TestCase):
    """Task 4 - Localizer.predict (lesson 1)"""

    def test_straight(self):
        loc = B.Localizer((1.0, 2.0, 0.0))
        ticks_per_m = 360 / (2 * math.pi * 0.05)
        loc.predict((round(0.05 * ticks_per_m), round(0.05 * ticks_per_m)), 0.0, 0.1)
        self.assertAlmostEqual(loc.pose[0], 1.05, places=3)
        self.assertAlmostEqual(loc.pose[1], 2.0, places=9)

    def test_gyro_sets_the_turn(self):
        loc = B.Localizer((0.0, 0.0, 0.0))
        loc.predict((10, 0), 0.5, 0.1)               # the wheels disagree, but the gyro says 0.05 rad
        self.assertAlmostEqual(loc.pose[2], 0.05, places=9)

    def test_uncertainty_grows(self):
        loc = B.Localizer((0.0, 0.0, 0.0))
        before = loc.ekf.P[0][0] + loc.ekf.P[1][1]
        for _ in range(50):
            loc.predict((100, 100), 0.1, 0.1)
        self.assertGreater(loc.ekf.P[0][0] + loc.ekf.P[1][1], before)


class Task05_Landmarks(unittest.TestCase):
    """Task 5 - Localizer.update_landmark (lesson 2)"""

    def sighting(self, pose, lid):
        lx, ly = LANDMARKS[lid]
        r = math.hypot(lx - pose[0], ly - pose[1])
        b = math.atan2(ly - pose[1], lx - pose[0]) - pose[2]
        return r, math.atan2(math.sin(b), math.cos(b))

    def test_pulls_towards_the_truth(self):
        truth = (3.0, 2.0, 0.3)
        loc = B.Localizer((3.15, 1.9, 0.33))
        lids = sorted(LANDMARKS)
        for _ in range(3):
            for lid in lids:
                if math.dist(LANDMARKS[lid], truth[:2]) < 5:
                    self.assertTrue(loc.update_landmark(lid, *self.sighting(truth, lid)) or True)
        self.assertLess(math.dist(loc.pose[:2], truth[:2]), 0.03)
        self.assertLess(abs(loc.pose[2] - truth[2]), 0.02)
        self.assertGreater(loc.updates, 0)

    def test_gate_rejects_outliers(self):
        loc = B.Localizer((3.0, 2.0, 0.0))
        lid = min(LANDMARKS, key=lambda i: math.dist(LANDMARKS[i], (3.0, 2.0)))
        r, b = self.sighting((3.0, 2.0, 0.0), lid)
        self.assertFalse(loc.update_landmark(lid, r + 3.0, b))
        self.assertEqual((loc.updates, loc.rejected), (0, 1))
        self.assertEqual(loc.pose, (3.0, 2.0, 0.0))
        self.assertTrue(loc.update_landmark(lid, r + 0.02, b))
        self.assertEqual(loc.updates, 1)


class Task06_Controller(unittest.TestCase):
    """Task 6 - Controller (lesson 2)"""

    def test_done_at_goal(self):
        c = B.Controller([(0, 0), (2, 0)])
        self.assertEqual(c.follow((1.95, 0.02, 0.0)), (0.0, 0.0, True))

    def test_straight_ahead(self):
        vl, vr, done = B.Controller([(0, 0), (5, 0)]).follow((0.0, 0.0, 0.0))
        self.assertFalse(done)
        self.assertAlmostEqual(vl, 0.5)
        self.assertAlmostEqual(vr, 0.5)
        vl, vr, _ = B.Controller([(0, 0), (5, 0)]).follow((0.0, 0.0, 0.0), speed_limit=0.25)
        self.assertAlmostEqual(vl + vr, 0.5)

    def test_turns_on_the_spot(self):
        vl, vr, _ = B.Controller([(0, 0), (0, 3)]).follow((0.0, 0.0, -1.0))
        self.assertAlmostEqual(vl, -vr)
        self.assertAlmostEqual(vr, 1.5 * 0.15)

    def test_steers_and_slows_near_the_end(self):
        c = B.Controller([(0, 0), (1, 0), (1, 1)])
        vl, vr, _ = c.follow((0.8, 0.0, 0.0))
        self.assertGreater(vr, vl)                    # turning left towards the corner
        self.assertEqual(c.index, 1)
        vl, vr, _ = B.Controller([(0, 0), (1, 0)]).follow((0.7, 0.0, 0.0))
        self.assertAlmostEqual(vl, 0.6 * 0.3 + 0.1)


class Task07_Safety(unittest.TestCase):
    """Task 7 - SafetyMonitor (lesson 2)"""

    def test_zones(self):
        s = B.SafetyMonitor()
        far = [(math.radians(a), 3.0) for a in range(-90, 91, 15)]
        self.assertEqual(s.check(far, 0.1), "go")
        self.assertEqual(s.check(far + [(0.2, 0.6)], 0.1), "slow")
        self.assertEqual(s.check(far + [(math.radians(80), 0.1)], 0.1), "go")   # beside, not in front
        self.assertEqual(s.check(far + [(-0.4, 0.3)], 0.1), "stop")
        self.assertEqual(s.check(far + [(0.0, 0.2)], 0.1), "stop")
        self.assertAlmostEqual(s.blocked_time, 0.2)
        self.assertEqual(s.stops, 2)
        s.check(far, 0.1)
        self.assertEqual(s.blocked_time, 0.0)

    def test_obstacle_cells(self):
        cells = B.SafetyMonitor().obstacle_cells([(0.0, 1.0), (math.pi / 2, 0.5), (0.3, 3.0)], (2.0, 2.0, 0.0))
        self.assertEqual(cells, {cell_of(3.0, 2.0), cell_of(3.2, 2.0), cell_of(2.0, 2.5), cell_of(2.0, 2.7)})


class Task08_DriveLeg(unittest.TestCase):
    """Task 8 - drive_leg (lesson 2)"""

    def test_drives_an_aisle(self):
        world = RoverWorld(start="shelf D1", seed=2)
        loc = B.Localizer(PLACES["shelf D1"] + (0.0,))
        r = B.drive_leg(world, loc, PLACES["shelf D2"], set())
        self.assertTrue(r["reached"])
        self.assertEqual(r["path"], [(8.85, 2.2), (8.85, 6.0)])
        self.assertLess(math.dist(world.pose[:2], PLACES["shelf D2"]), 0.3)
        self.assertLess(r["time"], 30)
        self.assertEqual(world.collisions, 0)
        self.assertGreater(loc.updates, 10)

    def test_waits_then_replans(self):
        s = SCENARIOS[5]                                  # a pallet blocks the cross-aisle on the way
        world, blocked = make_world(s), set()
        loc = B.Localizer(PLACES["shelf D1"] + (0.0,))
        self.assertTrue(B.drive_leg(world, loc, PLACES["shelf D2"], blocked)["reached"])
        r = B.drive_leg(world, loc, PLACES["dock A"], blocked)
        self.assertTrue(r["reached"])
        self.assertGreaterEqual(r["replans"], 1)
        self.assertGreater(r["stops"], 0)
        self.assertTrue(blocked)
        self.assertEqual(world.collisions, 0)

    def test_no_path(self):
        world = RoverWorld()
        wall = {(c, r) for r in range(40) for c in (29, 30)}
        r = B.drive_leg(world, B.Localizer(PLACES["charger"] + (0.0,)), PLACES["packing"], wall)
        self.assertFalse(r["reached"])
        self.assertIsNone(r["path"])
        self.assertEqual(world.time, 0.0)


class Task09_Mission(unittest.TestCase):
    """Task 9 - run_mission (lesson 2)"""

    def test_asks_instead_of_guessing(self):
        world = RoverWorld()
        rep = B.run_mission(world, "bring the red tote to dock C")
        self.assertIn("dock c", rep["question"])
        self.assertEqual(rep["legs"], [])
        self.assertEqual(world.time, 0.0)

    def test_single_delivery(self):
        world = RoverWorld(seed=3)
        rep = B.run_mission(world, "bring the red tote to dock A")
        self.assertIsNone(rep["question"])
        self.assertEqual([l["to"] for l in rep["legs"]], ["shelf A1", "dock A"])
        self.assertTrue(all(l["ok"] and l["reached"] for l in rep["legs"]))
        self.assertEqual(world.items["red tote"], "dock A")
        self.assertEqual(len(rep["paths"]), 2)
        self.assertAlmostEqual(rep["time"], world.time)
        self.assertLess(math.dist(rep["estimate"][:2], world.pose[:2]), 0.1)

    def test_stops_after_a_failed_action(self):
        world = RoverWorld(items=dict(ITEMS, **{"red tote": "dock B"}))     # it is not where the robot thinks
        rep = B.run_mission(world, "bring the red tote from shelf A1 to dock A and go to packing")
        self.assertEqual(len(rep["legs"]), 1)
        self.assertFalse(rep["legs"][0]["ok"])
        self.assertIn("out of reach", rep["legs"][0]["message"])


class Task10_Evaluate(unittest.TestCase):
    """Task 10 - evaluate (lesson 2)"""

    def test_scorecard(self):
        rows, summary = B.evaluate([SCENARIOS[0], SCENARIOS[7]], seed=1)
        self.assertEqual([r["name"] for r in rows], ["Single delivery", "Unknown place"])
        self.assertTrue(all(r["ok"] for r in rows))
        for key in ("reason", "time", "distance", "collisions", "replans", "stops", "pose_error", "min_clearance"):
            self.assertIn(key, rows[0])
        self.assertEqual(rows[1]["pose_error"], 0.0)
        self.assertEqual(summary["success_rate"], 1.0)
        self.assertEqual(summary["collisions"], 0)
        self.assertAlmostEqual(summary["mean_pose_error"], rows[0]["pose_error"])
        self.assertAlmostEqual(summary["total_time"], rows[0]["time"])
        self.assertGreater(rows[0]["distance"], 5)


if __name__ == "__main__":
    unittest.main()
