import math
import unittest

import diffdrive as D


class Close(unittest.TestCase):
    def assertVecAlmostEqual(self, got, want, places=6):
        self.assertEqual(len(got), len(want), "expected %d numbers, got %r" % (len(want), got))
        for g, w in zip(got, want):
            self.assertAlmostEqual(g, w, places=places, msg="got %r, expected %r" % (got, want))


class Task01_TicksToDistance(Close):
    """Task 1 - ticks_to_distance (lesson 1)"""

    def test_full_turn(self):
        self.assertAlmostEqual(D.ticks_to_distance(360, 360, 0.05), 2 * math.pi * 0.05)

    def test_part_turns(self):
        self.assertAlmostEqual(D.ticks_to_distance(90, 360, 0.05), 0.0785398, places=6)
        self.assertAlmostEqual(D.ticks_to_distance(1000, 2048, 0.035), 2 * math.pi * 0.035 * 1000 / 2048)
        self.assertEqual(D.ticks_to_distance(0, 360, 0.05), 0)

    def test_backwards(self):
        self.assertAlmostEqual(D.ticks_to_distance(-180, 360, 0.05), -0.1570796, places=6)


class Task02_Ultrasonic(Close):
    """Task 2 - ultrasonic_distance (lesson 1)"""

    def test_room_temperature(self):
        self.assertAlmostEqual(D.ultrasonic_distance(0.01), 1.7171, places=6)
        self.assertAlmostEqual(D.ultrasonic_distance(0.0058, 20.0), 343.42 * 0.0058 / 2, places=9)

    def test_temperature_matters(self):
        self.assertAlmostEqual(D.ultrasonic_distance(0.01, temp_c=0.0), 1.6565, places=6)
        self.assertAlmostEqual(D.ultrasonic_distance(0.01, temp_c=35.0), (331.3 + 0.606 * 35) * 0.005, places=9)

    def test_zero_and_negative(self):
        self.assertEqual(D.ultrasonic_distance(0.0), 0.0)
        with self.assertRaises(ValueError):
            D.ultrasonic_distance(-0.001)


class Task03_MotorCommand(Close):
    """Task 3 - motor_command (lesson 1)"""

    def test_in_range(self):
        self.assertAlmostEqual(D.motor_command(0.2, 0.8), 0.25)
        self.assertAlmostEqual(D.motor_command(0.5, 0.8), 0.625)
        self.assertAlmostEqual(D.motor_command(-0.4, 0.8), -0.5)
        self.assertAlmostEqual(D.motor_command(0.0, 1.0), 0.0)

    def test_saturates(self):
        self.assertEqual(D.motor_command(0.9, 0.8), 1.0)
        self.assertEqual(D.motor_command(-1.4, 0.8), -1.0)

    def test_bad_max(self):
        with self.assertRaises(ValueError):
            D.motor_command(0.5, 0.0)
        with self.assertRaises(ValueError):
            D.motor_command(0.5, -1.0)


class Task04_IntegrateGyro(Close):
    """Task 4 - integrate_gyro (lesson 2)"""

    def test_constant_rate(self):
        h = D.integrate_gyro([0.1, 0.1, 0.1], 0.5)
        self.assertVecAlmostEqual(h, [0.0, 0.05, 0.1, 0.15])

    def test_start_and_sign(self):
        self.assertVecAlmostEqual(D.integrate_gyro([1.0, -1.0], 0.5, start=2.0), [2.0, 2.5, 2.0])

    def test_empty(self):
        self.assertEqual(list(D.integrate_gyro([], 0.1, start=1.0)), [1.0])

    def test_length_and_no_wrapping(self):
        h = D.integrate_gyro([1.0] * 100, 0.1)
        self.assertEqual(len(h), 101, "100 readings should give 101 headings")
        self.assertAlmostEqual(h[-1], 10.0, places=6, msg="headings should keep growing, not wrap")

    def test_returns_list(self):
        self.assertIsInstance(D.integrate_gyro([0.2], 1.0), list)


class Task05_BodyVelocity(Close):
    """Task 5 - body_velocity (lesson 3)"""

    def test_lesson_cases(self):
        self.assertVecAlmostEqual(D.body_velocity(0.5, 0.5, 0.3), (0.5, 0.0))
        self.assertVecAlmostEqual(D.body_velocity(-0.3, 0.3, 0.3), (0.0, 2.0))
        self.assertVecAlmostEqual(D.body_velocity(0.4, 0.6, 0.3), (0.5, 0.2 / 0.3))
        self.assertVecAlmostEqual(D.body_velocity(0.0, 0.5, 0.3), (0.25, 0.5 / 0.3))

    def test_turning_right_is_negative(self):
        v, omega = D.body_velocity(0.6, 0.4, 0.3)
        self.assertLess(omega, 0, "a faster LEFT wheel turns the robot right (clockwise), so omega < 0")


class Task06_WheelSpeeds(Close):
    """Task 6 - wheel_speeds (lesson 3)"""

    def test_cases(self):
        self.assertVecAlmostEqual(D.wheel_speeds(0.5, 0.0, 0.3), (0.5, 0.5))
        self.assertVecAlmostEqual(D.wheel_speeds(0.0, 2.0, 0.3), (-0.3, 0.3))
        self.assertVecAlmostEqual(D.wheel_speeds(0.5, 0.2 / 0.3, 0.3), (0.4, 0.6))

    def test_round_trip(self):
        for v, w in [(0.3, 0.0), (0.4, 1.2), (-0.2, -0.7), (0.0, 3.0)]:
            vl, vr = D.wheel_speeds(v, w, 0.42)
            self.assertVecAlmostEqual(D.body_velocity(vl, vr, 0.42), (v, w))


class Task07_StepPose(Close):
    """Task 7 - step_pose (lesson 3)"""

    def test_straight_and_spin(self):
        self.assertVecAlmostEqual(D.step_pose((0, 0, 0), 1.0, 0.0, 0.5), (0.5, 0.0, 0.0))
        self.assertVecAlmostEqual(D.step_pose((0, 0, 0), 0.0, 1.0, 0.5), (0.0, 0.0, 0.5))
        self.assertVecAlmostEqual(D.step_pose((1, 2, math.pi / 2), 1.0, 0.0, 1.0), (1.0, 3.0, math.pi / 2))

    def test_midpoint_heading(self):
        got = D.step_pose((0, 0, 0), 1.0, 1.0, 0.2)
        self.assertVecAlmostEqual(got, (0.2 * math.cos(0.1), 0.2 * math.sin(0.1), 0.2))

    def test_arc_accuracy(self):
        pose = (0.0, 0.0, 0.0)
        for _ in range(100):                       # 5 s on an arc of radius 1 m, dt = 0.05 s
            pose = D.step_pose(pose, 0.5, 0.5, 0.05)
        exact = (math.sin(2.5), 1 - math.cos(2.5))
        err = math.hypot(pose[0] - exact[0], pose[1] - exact[1])
        self.assertLess(err, 1e-4, "error %.6f m is too big: use the MIDPOINT heading" % err)

    def test_no_wrapping(self):
        self.assertAlmostEqual(D.step_pose((0, 0, 3.0), 0.0, 1.0, 1.0)[2], 4.0)


class Task08_Odometry(Close):
    """Task 8 - the Odometry class (lesson 3)"""

    def make(self, **kw):
        return D.Odometry(wheel_radius=0.05, ticks_per_rev=360, wheel_base=0.3, **kw)

    def test_starts_at_origin(self):
        odo = self.make()
        self.assertVecAlmostEqual(odo.pose, (0.0, 0.0, 0.0))
        self.assertEqual(odo.distance, 0.0)

    def test_straight(self):
        odo = self.make()
        pose = odo.update(360, 360)
        self.assertVecAlmostEqual(pose, (2 * math.pi * 0.05, 0.0, 0.0))
        self.assertVecAlmostEqual(odo.pose, pose)

    def test_lesson_example(self):
        odo = self.make()
        for _ in range(10):
            odo.update(20, 20)
        for _ in range(10):
            odo.update(-5, 5)
        m = 2 * math.pi * 0.05 / 360
        self.assertVecAlmostEqual(odo.pose, (200 * m, 0.0, 100 * m / 0.3))

    def test_arc_uses_midpoint(self):
        odo = self.make()
        odo.update(30, 60)
        m = 2 * math.pi * 0.05 / 360
        d, dth = 45 * m, 30 * m / 0.3
        self.assertVecAlmostEqual(odo.pose, (d * math.cos(dth / 2), d * math.sin(dth / 2), dth))

    def test_start_pose(self):
        odo = self.make(pose=(1.0, 2.0, math.pi / 2))
        odo.update(360, 360)
        self.assertVecAlmostEqual(odo.pose, (1.0, 2.0 + 2 * math.pi * 0.05, math.pi / 2))

    def test_distance(self):
        odo = self.make()
        odo.update(360, 360)
        odo.update(-360, -360)
        odo.update(-90, 90)                        # spinning on the spot moves the centre nowhere
        self.assertAlmostEqual(odo.distance, 2 * 2 * math.pi * 0.05)
        self.assertVecAlmostEqual(odo.pose[:2], (0.0, 0.0))


if __name__ == "__main__":
    unittest.main()
