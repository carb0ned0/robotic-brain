"""Project 1, part B: reference solution."""
import math


class Robot:
    DRAIN_PER_METRE = 0.5

    def __init__(self, name, x=0.0, y=0.0, heading_deg=0.0):
        self.name = name
        self.x = x
        self.y = y
        self.heading_deg = heading_deg % 360
        self.battery = 100.0
        self.odometer = 0.0
        self.history = [(x, y)]

    def turn(self, degrees):
        self.heading_deg = (self.heading_deg + degrees) % 360

    def forward(self, distance):
        cost = self.DRAIN_PER_METRE * abs(distance)
        if self.battery - cost < 0:
            raise RuntimeError("battery empty")
        h = math.radians(self.heading_deg)
        self.x += distance * math.cos(h)
        self.y += distance * math.sin(h)
        self.odometer += abs(distance)
        self.battery -= cost
        self.history.append((self.x, self.y))

    def pose(self):
        return (self.x, self.y, self.heading_deg)

    def distance_from_start(self):
        x0, y0 = self.history[0]
        return math.hypot(self.x - x0, self.y - y0)

    def __repr__(self):
        return ("Robot(%r, x=%.2f, y=%.2f, heading=%.0f, battery=%.1f)"
                % (self.name, self.x, self.y, self.heading_deg, self.battery))
