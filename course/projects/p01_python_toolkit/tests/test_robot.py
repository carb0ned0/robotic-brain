import math
import unittest

from robot import Robot


class Task08_RobotClass(unittest.TestCase):
    """Task 8 - the Robot class (lesson 4)"""

    def test_init_defaults(self):
        r = Robot("Rover")
        self.assertEqual(r.name, "Rover")
        self.assertEqual((r.x, r.y, r.heading_deg), (0.0, 0.0, 0.0))
        self.assertEqual(r.battery, 100.0)
        self.assertEqual(r.odometer, 0.0)
        self.assertEqual(r.history, [(0.0, 0.0)])

    def test_init_position(self):
        r = Robot("B", x=2.0, y=-1.0, heading_deg=90.0)
        self.assertEqual(r.history, [(2.0, -1.0)])
        self.assertEqual(r.heading_deg, 90.0)

    def test_turn_wraps(self):
        r = Robot("T")
        r.turn(450)
        self.assertAlmostEqual(r.heading_deg, 90.0)
        r.turn(-180)
        self.assertAlmostEqual(r.heading_deg, 270.0)

    def test_forward_moves_along_heading(self):
        r = Robot("F")
        r.forward(2.0)
        self.assertAlmostEqual(r.x, 2.0)
        self.assertAlmostEqual(r.y, 0.0)
        r.turn(90)
        r.forward(1.5)
        self.assertAlmostEqual(r.x, 2.0)
        self.assertAlmostEqual(r.y, 1.5)
        self.assertEqual(len(r.history), 3)

    def test_odometer_and_battery(self):
        r = Robot("O")
        r.forward(4.0)
        r.forward(-1.0)
        self.assertAlmostEqual(r.odometer, 5.0, msg="reversing still adds to the odometer")
        self.assertAlmostEqual(r.battery, 100.0 - 0.5 * 5.0)

    def test_battery_empty(self):
        r = Robot("E")
        r.forward(150.0)          # uses 75%
        with self.assertRaises(RuntimeError):
            r.forward(60.0)       # would need 30%
        self.assertAlmostEqual(r.x, 150.0, msg="the robot must not move when the battery is too low")
        self.assertAlmostEqual(r.battery, 25.0)

    def test_pose_and_distance(self):
        r = Robot("P")
        r.forward(3.0)
        r.turn(90)
        r.forward(4.0)
        x, y, h = r.pose()
        self.assertAlmostEqual(x, 3.0)
        self.assertAlmostEqual(y, 4.0)
        self.assertAlmostEqual(h, 90.0)
        self.assertAlmostEqual(r.distance_from_start(), 5.0)

    def test_square_comes_home(self):
        r = Robot("S", x=1.0, y=1.0)
        for _ in range(4):
            r.forward(2.0)
            r.turn(90)
        self.assertAlmostEqual(r.distance_from_start(), 0.0)
        self.assertTrue(math.isclose(r.odometer, 8.0))


if __name__ == "__main__":
    unittest.main()
