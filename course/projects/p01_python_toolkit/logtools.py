"""Project 1, part C: reading and summarising a sensor log (Tasks 9 and 10, lesson 5)."""
import csv
import json


def parse_log(path):
    """Task 9. Read a CSV log whose header is `time,distance,battery`.

    Return a tuple (rows, bad_count):
      rows       list of dicts {"time": float, "distance": float, "battery": float},
                 one for every data line where all three fields convert to float
      bad_count  how many data lines could NOT be parsed (missing or non-numeric fields)

    Hints: open the file with  open(path, newline="")  and use csv.DictReader.
    A missing field comes back as None or "", so float() raises TypeError or
    ValueError. Catch both:  except (TypeError, ValueError):
    """
    raise NotImplementedError("Task 9: parse_log")


def write_report(rows, bad_count, path):
    """Task 10. Write a JSON summary of the log to `path`, and also return it as a dict.

    The dict must have exactly these keys:
      "rows"          number of good rows
      "bad_rows"      bad_count
      "duration_s"    last time minus first time  (0.0 if fewer than 2 rows)
      "closest_m"     the smallest distance       (None if there are no rows)
      "battery_used"  first battery minus last battery  (0.0 if fewer than 2 rows)

    Round the float values to 3 decimal places with round(value, 3).
    Write the file with json.dump(report, f, indent=2).
    """
    raise NotImplementedError("Task 10: write_report")
