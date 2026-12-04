"""A 2-D grid world with a simulated lidar (Modules 7, 8 and the capstone).

GridMap stores occupancy on a grid of square cells. Cell (col, row) covers
x in [col*res, (col+1)*res) and y in [row*res, (row+1)*res); row 0 is at the
bottom (y = 0). Build one from strings where '#' is a wall and '.' is free:
the FIRST string is the TOP row, so the map reads like a picture.

    m = GridMap.from_strings(["#####",
                              "#...#",
                              "#####"], resolution=0.5)
    m.raycast(1.0, 0.75, 0.0, max_range=5.0)    distance to the first wall
    lidar_scan(m, (x, y, theta), n_beams=36, max_range=8.0, noise=0.02, rng=rng)
"""
import math
import random


class GridMap:
    def __init__(self, width, height, resolution=0.1, cells=None):
        self.width, self.height, self.res = width, height, float(resolution)
        self.cells = cells if cells is not None else [[0] * width for _ in range(height)]

    @classmethod
    def from_strings(cls, rows, resolution=0.1):
        h, w = len(rows), max(len(r) for r in rows)
        cells = [[0] * w for _ in range(h)]
        for i, line in enumerate(rows):
            for j, ch in enumerate(line):
                if ch == "#":
                    cells[h - 1 - i][j] = 1
        return cls(w, h, resolution, cells)

    @property
    def size(self):
        return self.width * self.res, self.height * self.res

    def cell_of(self, x, y):
        return int(math.floor(x / self.res)), int(math.floor(y / self.res))

    def center_of(self, col, row):
        return (col + 0.5) * self.res, (row + 0.5) * self.res

    def in_bounds(self, col, row):
        return 0 <= col < self.width and 0 <= row < self.height

    def occupied_cell(self, col, row):
        return (not self.in_bounds(col, row)) or self.cells[row][col] == 1

    def occupied(self, x, y):
        return self.occupied_cell(*self.cell_of(x, y))

    def free_cells(self):
        return [(c, r) for r in range(self.height) for c in range(self.width) if not self.cells[r][c]]

    def sample_free(self, rng=random, margin=0):
        """A random (x, y) in a free cell at least `margin` cells from any wall."""
        while True:
            c, r = rng.randrange(self.width), rng.randrange(self.height)
            if all(not self.occupied_cell(c + dc, r + dr) for dc in range(-margin, margin + 1)
                   for dr in range(-margin, margin + 1)):
                return (c + rng.random()) * self.res, (r + rng.random()) * self.res

    def raycast(self, x, y, angle, max_range):
        """Distance from (x, y) along `angle` to the first occupied cell, or max_range.
        Exact grid traversal (Amanatides and Woo), so no wall is ever skipped."""
        col, row = self.cell_of(x, y)
        if self.occupied_cell(col, row):
            return 0.0
        dx, dy = math.cos(angle), math.sin(angle)
        step_c = 1 if dx > 0 else -1
        step_r = 1 if dy > 0 else -1
        t_max_c = (((col + (step_c > 0)) * self.res - x) / dx) if dx != 0 else float("inf")
        t_max_r = (((row + (step_r > 0)) * self.res - y) / dy) if dy != 0 else float("inf")
        t_dc = abs(self.res / dx) if dx != 0 else float("inf")
        t_dr = abs(self.res / dy) if dy != 0 else float("inf")
        while True:
            if t_max_c < t_max_r:
                t = t_max_c
                t_max_c += t_dc
                col += step_c
            else:
                t = t_max_r
                t_max_r += t_dr
                row += step_r
            if t >= max_range:
                return max_range
            if self.occupied_cell(col, row):
                return t

    def to_strings(self):
        return ["".join("#" if v else "." for v in row) for row in reversed(self.cells)]


def distance_field(grid, max_dist=2.0):
    """For every cell, the distance (metres) from its centre to the nearest occupied cell's centre,
    capped at max_dist. Index it as field[row][col]. Used for the "likelihood field" sensor model:
    a lidar beam's end point should land close to a wall, so its distance to the nearest wall is its error."""
    reach = int(math.ceil(max_dist / grid.res))
    occ = [(c, r) for r in range(grid.height) for c in range(grid.width) if grid.cells[r][c]]
    field = [[max_dist] * grid.width for _ in range(grid.height)]
    for oc, orow in occ:
        for r in range(max(0, orow - reach), min(grid.height, orow + reach + 1)):
            row = field[r]
            for c in range(max(0, oc - reach), min(grid.width, oc + reach + 1)):
                d = math.hypot(c - oc, r - orow) * grid.res
                if d < row[c]:
                    row[c] = d
    return field


def field_lookup(grid, field, x, y):
    """Distance to the nearest wall at (x, y) from a distance_field; 0 outside the map."""
    c, r = grid.cell_of(x, y)
    if not grid.in_bounds(c, r):
        return 0.0
    return field[r][c]


def beam_angles(n_beams, fov=2 * math.pi):
    """Beam directions relative to the robot's heading, spread evenly over fov."""
    if fov >= 2 * math.pi - 1e-9:
        return [2 * math.pi * k / n_beams - math.pi for k in range(n_beams)]
    return [-fov / 2 + fov * k / (n_beams - 1) for k in range(n_beams)]


def lidar_scan(grid, pose, n_beams=36, max_range=8.0, fov=2 * math.pi, noise=0.0, rng=random, p_random=0.0):
    """Simulated lidar: list of (relative angle, measured range). With probability p_random a
    beam returns a random range (a reflection or a passer-by), like a real sensor."""
    x, y, th = pose
    out = []
    for a in beam_angles(n_beams, fov):
        r = grid.raycast(x, y, th + a, max_range)
        if p_random and rng.random() < p_random:
            r = rng.uniform(0, max_range)
        elif noise and r < max_range:
            r = min(max_range, max(0.0, r + rng.gauss(0, noise)))
        out.append((a, r))
    return out


DEMO_MAP = [
    "########################################",
    "#..........#...........................#",
    "#..........#...........................#",
    "#..........#.......#######.............#",
    "#..........#.......#.....#.............#",
    "#..................#.....#......####...#",
    "#..................#.....#......#..#...#",
    "#..........#.......###.###......#..#...#",
    "#..........#....................####...#",
    "######.#####...........................#",
    "#..........#...........................#",
    "#..........#.......#####...............#",
    "#..........#...........#.......#########",
    "#......................#.......#.......#",
    "#......................#.......#.......#",
    "#..........#...........#...............#",
    "#..........#...........#.......#.......#",
    "#..........#####..######.......#.......#",
    "#..........#...................#.......#",
    "########################################",
]


def demo_map(resolution=0.25):
    """A 10 m x 5 m floor with rooms, doorways and a few repeated shapes, at 0.25 m per cell."""
    return GridMap.from_strings(DEMO_MAP, resolution)
