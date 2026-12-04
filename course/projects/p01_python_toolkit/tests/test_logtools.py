import json
import os
import tempfile
import unittest
from pathlib import Path

import logtools

DATA = Path(__file__).resolve().parent.parent / "data" / "sensor_log.csv"

SAMPLE = """time,distance,battery
0.0,1.50,100
0.5,1.40,99.9
1.0,,99.8
1.5,oops,99.7
2.0,1.10
2.5,0.95,99.5
"""


class Task09_ParseLog(unittest.TestCase):
    """Task 9 - parse_log (lesson 5)"""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.dir.name, "log.csv")
        with open(self.path, "w") as f:
            f.write(SAMPLE)

    def tearDown(self):
        self.dir.cleanup()

    def test_counts(self):
        rows, bad = logtools.parse_log(self.path)
        self.assertEqual(len(rows), 3, "three lines are valid")
        self.assertEqual(bad, 3, "an empty field, a non-number and a missing column are all bad")

    def test_values_are_floats(self):
        rows, _bad = logtools.parse_log(self.path)
        self.assertEqual(rows[0], {"time": 0.0, "distance": 1.5, "battery": 100.0})
        self.assertIsInstance(rows[-1]["battery"], float)
        self.assertAlmostEqual(rows[-1]["distance"], 0.95)

    def test_real_log(self):
        rows, bad = logtools.parse_log(DATA)
        self.assertEqual(bad, 6)
        self.assertEqual(len(rows), 114)


class Task10_WriteReport(unittest.TestCase):
    """Task 10 - write_report (lesson 5)"""

    def setUp(self):
        self.dir = tempfile.TemporaryDirectory()
        self.out = os.path.join(self.dir.name, "summary.json")

    def tearDown(self):
        self.dir.cleanup()

    def test_report_values(self):
        rows = [{"time": 1.0, "distance": 2.0, "battery": 90.0},
                {"time": 3.5, "distance": 0.4567, "battery": 89.5},
                {"time": 6.0, "distance": 1.0, "battery": 88.75}]
        rep = logtools.write_report(rows, 2, self.out)
        self.assertEqual(rep, {"rows": 3, "bad_rows": 2, "duration_s": 5.0, "closest_m": 0.457, "battery_used": 1.25})

    def test_file_written(self):
        rows = [{"time": 0.0, "distance": 1.0, "battery": 50.0},
                {"time": 2.0, "distance": 0.5, "battery": 49.0}]
        rep = logtools.write_report(rows, 0, self.out)
        with open(self.out) as f:
            self.assertEqual(json.load(f), rep)

    def test_empty(self):
        rep = logtools.write_report([], 4, self.out)
        self.assertEqual(rep, {"rows": 0, "bad_rows": 4, "duration_s": 0.0, "closest_m": None, "battery_used": 0.0})


if __name__ == "__main__":
    unittest.main()
