import unittest

import toolkit as T


class Task01_BatteryRuntime(unittest.TestCase):
    """Task 1 - battery_runtime_hours (lesson 1)"""

    def test_no_reserve(self):
        self.assertAlmostEqual(T.battery_runtime_hours(5000, 1000), 5.0)

    def test_with_reserve(self):
        self.assertAlmostEqual(T.battery_runtime_hours(5000, 1200, reserve=0.2), 4000 / 1200)

    def test_small_draw(self):
        self.assertAlmostEqual(T.battery_runtime_hours(2200, 400, 0.1), 2200 * 0.9 / 400)


class Task02_FormatDuration(unittest.TestCase):
    """Task 2 - format_duration (lesson 1)"""

    def test_examples(self):
        self.assertEqual(T.format_duration(3.3333), "3 h 20 min")
        self.assertEqual(T.format_duration(0.5), "0 h 30 min")

    def test_rounds_up_to_next_hour(self):
        self.assertEqual(T.format_duration(1.999), "2 h 0 min")

    def test_zero_and_long(self):
        self.assertEqual(T.format_duration(0), "0 h 0 min")
        self.assertEqual(T.format_duration(10.25), "10 h 15 min")


class Task03_SpeedCommand(unittest.TestCase):
    """Task 3 - speed_command (lesson 2)"""

    def test_stop(self):
        self.assertEqual(T.speed_command(0.1), "stop")
        self.assertEqual(T.speed_command(0.29), "stop")

    def test_boundaries(self):
        self.assertEqual(T.speed_command(0.3), "slow", "0.3 m is not less than 0.3, so slow")
        self.assertEqual(T.speed_command(0.99), "slow")
        self.assertEqual(T.speed_command(1.0), "cruise", "1.0 m is not less than 1.0, so cruise")

    def test_far(self):
        self.assertEqual(T.speed_command(7.5), "cruise")

    def test_sensor_failure_is_safe(self):
        self.assertEqual(T.speed_command(0), "stop")
        self.assertEqual(T.speed_command(-1.0), "stop")


class Task04_CountClose(unittest.TestCase):
    """Task 4 - count_close (lesson 2)"""

    def test_example(self):
        self.assertEqual(T.count_close([0.5, 1.2, 0.0, 0.2, 3.0], 1.0), 2)

    def test_strictly_below(self):
        self.assertEqual(T.count_close([1.0, 1.0], 1.0), 0)

    def test_ignores_errors(self):
        self.assertEqual(T.count_close([-0.5, 0.4, 0.0], 1.0), 1)

    def test_empty(self):
        self.assertEqual(T.count_close([], 1.0), 0)


class Task05_MovingAverage(unittest.TestCase):
    """Task 5 - moving_average (lesson 3)"""

    def assertListAlmost(self, got, want):
        self.assertEqual(len(got), len(want), "got %r, want %r" % (got, want))
        for g, w in zip(got, want):
            self.assertAlmostEqual(g, w)

    def test_example(self):
        self.assertListAlmost(T.moving_average([1, 2, 3, 4], 2), [1.5, 2.5, 3.5])

    def test_window_one(self):
        self.assertListAlmost(T.moving_average([3, 1, 2], 1), [3, 1, 2])

    def test_window_equals_length(self):
        self.assertListAlmost(T.moving_average([1, 2, 6], 3), [3.0])

    def test_window_too_long(self):
        self.assertEqual(T.moving_average([1, 2, 3], 5), [])

    def test_bad_window(self):
        with self.assertRaises(ValueError):
            T.moving_average([1, 2, 3], 0)


class Task06_ClosestObstacle(unittest.TestCase):
    """Task 6 - closest_obstacle (lesson 3)"""

    def test_example(self):
        self.assertEqual(T.closest_obstacle([2.0, 0.0, 0.7, 1.5]), (2, 0.7))

    def test_tie_takes_lower_index(self):
        self.assertEqual(T.closest_obstacle([1.0, 0.5, 0.5]), (1, 0.5))

    def test_no_valid(self):
        self.assertIsNone(T.closest_obstacle([0.0, -1.0]))
        self.assertIsNone(T.closest_obstacle([]))


class Task07_Summarize(unittest.TestCase):
    """Task 7 - summarize (lesson 3)"""

    def test_example(self):
        s = T.summarize([1.0, 0.0, 3.0])
        self.assertEqual(set(s), {"count", "min", "max", "mean"}, "keys must be count, min, max, mean")
        self.assertEqual(s["count"], 2)
        self.assertEqual(s["min"], 1.0)
        self.assertEqual(s["max"], 3.0)
        self.assertAlmostEqual(s["mean"], 2.0)

    def test_empty(self):
        self.assertEqual(T.summarize([]), {"count": 0, "min": None, "max": None, "mean": None})
        self.assertEqual(T.summarize([0, -2]), {"count": 0, "min": None, "max": None, "mean": None})


if __name__ == "__main__":
    unittest.main()
