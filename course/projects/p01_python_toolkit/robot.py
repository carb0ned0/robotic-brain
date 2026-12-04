"""Project 1, part B: a Robot class (Task 8, lesson 4)."""
import math


class Robot:
    """A robot on a flat floor that remembers where it has been.

    Robot("Rover") starts at x=0, y=0 with heading 0 degrees (facing along +x).

    In __init__, create these attributes:
        name, x, y, heading_deg   from the arguments
        battery  = 100.0          percent
        odometer = 0.0            total metres driven (always counts up)
        history  = [(x, y)]       list of positions, starting with the start position
    """

    DRAIN_PER_METRE = 0.5   # battery percent used per metre driven (a class constant)

    def __init__(self, name, x=0.0, y=0.0, heading_deg=0.0):
        raise NotImplementedError("Task 8a: __init__")

    def turn(self, degrees):
        """Turn by `degrees` (positive = anticlockwise). Keep heading_deg in [0, 360)."""
        raise NotImplementedError("Task 8b: turn")

    def forward(self, distance):
        """Drive `distance` metres along the current heading (negative = reverse).

        - Move x by distance * cos(heading) and y by distance * sin(heading),
          with the heading converted to radians (math.radians).
        - Add abs(distance) to the odometer and append the new (x, y) to history.
        - Use up DRAIN_PER_METRE * abs(distance) of battery.
        - If that would take the battery below 0, raise RuntimeError("battery empty")
          and do not move at all.
        """
        raise NotImplementedError("Task 8c: forward")

    def pose(self):
        """Return the tuple (x, y, heading_deg)."""
        raise NotImplementedError("Task 8d: pose")

    def distance_from_start(self):
        """Straight-line distance from the first position in history to the current one.

        Hint: math.hypot(dx, dy) is the length of the vector (dx, dy).
        """
        raise NotImplementedError("Task 8e: distance_from_start")

    def __repr__(self):
        return ("Robot(%r, x=%.2f, y=%.2f, heading=%.0f, battery=%.1f)"
                % (self.name, self.x, self.y, self.heading_deg, self.battery))
