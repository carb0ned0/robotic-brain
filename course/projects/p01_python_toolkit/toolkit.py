"""Project 1, part A: small robot utilities (Tasks 1 to 7).

Fill in each function. Delete the `raise NotImplementedError(...)` line and
write your code in its place. Check your work from the projects folder with:

    python3 check.py p01

Each docstring says exactly what the function must do, with examples.
"""


def battery_runtime_hours(capacity_mah, draw_ma, reserve=0.0):
    """Task 1 (lesson 1). How many hours a battery can run while keeping a reserve.

    capacity_mah  battery capacity in milliamp-hours, for example 5000
    draw_ma       average current draw in milliamps, for example 1200
    reserve       fraction of the capacity to leave unused, for example 0.2 for 20%

    battery_runtime_hours(5000, 1000)              -> 5.0
    battery_runtime_hours(5000, 1200, reserve=0.2) -> 3.3333...
    """
    raise NotImplementedError("Task 1: battery_runtime_hours")


def format_duration(hours):
    """Task 2 (lesson 1). Format a number of hours as text such as "3 h 20 min".

    Round to the nearest whole minute FIRST, so 1.999 hours becomes "2 h 0 min".

    format_duration(3.3333) -> "3 h 20 min"
    format_duration(0.5)    -> "0 h 30 min"
    format_duration(1.999)  -> "2 h 0 min"

    Hint: total_minutes = round(hours * 60), then use // and % with 60.
    """
    raise NotImplementedError("Task 2: format_duration")


def speed_command(distance):
    """Task 3 (lesson 2). Choose a driving command from the distance ahead, in metres.

    distance < 0.3            -> "stop"
    0.3 <= distance < 1.0     -> "slow"
    distance >= 1.0           -> "cruise"

    A distance of 0 or less means the sensor failed: return "stop" to be safe.
    """
    raise NotImplementedError("Task 3: speed_command")


def count_close(readings, threshold):
    """Task 4 (lesson 2). Count the readings that are strictly below `threshold`.

    Readings of 0 or less are sensor errors: ignore them.

    count_close([0.5, 1.2, 0.0, 0.2, 3.0], 1.0) -> 2
    """
    raise NotImplementedError("Task 4: count_close")


def moving_average(values, window):
    """Task 5 (lesson 3). Averages of each run of `window` consecutive values.

    moving_average([1, 2, 3, 4], 2) -> [1.5, 2.5, 3.5]
    moving_average([1, 2, 3], 5)    -> []      (window longer than the data)

    If window is less than 1, raise ValueError. (Lesson 5 explains `raise`;
    for now just write:  raise ValueError("window must be at least 1")  )
    """
    raise NotImplementedError("Task 5: moving_average")


def closest_obstacle(scan):
    """Task 6 (lesson 3). Find the nearest valid reading in a lidar scan.

    Return a tuple (index, distance) for the smallest reading greater than 0.
    If two readings tie, return the one with the lower index.
    If there are no valid readings, return None.

    closest_obstacle([2.0, 0.0, 0.7, 1.5]) -> (2, 0.7)
    """
    raise NotImplementedError("Task 6: closest_obstacle")


def summarize(readings):
    """Task 7 (lesson 3). Summarise the valid readings (those greater than 0).

    summarize([1.0, 0.0, 3.0]) -> {"count": 2, "min": 1.0, "max": 3.0, "mean": 2.0}

    With no valid readings return
        {"count": 0, "min": None, "max": None, "mean": None}
    """
    raise NotImplementedError("Task 7: summarize")
