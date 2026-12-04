import math
import random
import unittest

import navigate as N


def grid(rows):
    """Build cells from strings ('#' blocked), first string = TOP row, like GridMap."""
    h = len(rows)
    return [[1 if rows[h - 1 - r][c] == "#" else 0 for c in range(len(rows[0]))] for r in range(h)]


def empty(w, h):
    return [[0] * w for _ in range(h)]


WALL = grid(["..........",
             "..........",
             "....#.....",
             "....#.....",
             "....#.....",
             "....#.....",
             "....#....."])

MAZE = grid(["#.........",
             "#.######.#",
             "#.#....#.#",
             "#.#.##.#.#",
             "#...#..#.#",
             "#####.##.#",
             "#........#"])


def valid(cells, path, diagonal):
    for a, b in zip(path, path[1:]):
        dc, dr = b[0] - a[0], b[1] - a[1]
        if max(abs(dc), abs(dr)) != 1 or (not diagonal and abs(dc) + abs(dr) != 1):
            return False
        if abs(dc) + abs(dr) == 2 and (N.blocked(cells, (a[0] + dc, a[1])) or N.blocked(cells, (a[0], a[1] + dr))):
            return False
    return all(not N.blocked(cells, c) for c in path)


class Task01_Neighbors(unittest.TestCase):
    """Task 1 - neighbors (lesson 1)"""

    def test_open_grid(self):
        nb = N.neighbors(empty(3, 3), (1, 1))
        self.assertEqual(len(nb), 8)
        self.assertEqual(sorted(c for c, _ in nb), sorted((1 + dc, 1 + dr) for dc in (-1, 0, 1) for dr in (-1, 0, 1) if dc or dr))
        for c, length in nb:
            self.assertAlmostEqual(length, math.hypot(c[0] - 1, c[1] - 1))

    def test_edges_and_four_connected(self):
        self.assertEqual(sorted(N.neighbors(empty(3, 3), (0, 0), diagonal=False)), [((0, 1), 1.0), ((1, 0), 1.0)])
        self.assertEqual(len(N.neighbors(empty(3, 3), (0, 0))), 3)

    def test_no_corner_cutting(self):
        cells = grid(["...",
                      ".#.",
                      "..."])
        got = sorted(c for c, _ in N.neighbors(cells, (0, 0)))
        self.assertEqual(got, [(0, 1), (1, 0)], "the diagonal to (1, 1) is blocked, and no corner cutting")
        cells = grid(["#..",
                      "...",
                      "..."])
        got = sorted(c for c, _ in N.neighbors(cells, (1, 1)))
        self.assertNotIn((0, 2), got)
        self.assertIn((2, 2), got)
        self.assertEqual(len(got), 7)


class Task02_BFS(unittest.TestCase):
    """Task 2 - bfs (lesson 1)"""

    def test_maze(self):
        path = N.bfs(MAZE, (1, 0), (3, 4))
        self.assertIsNotNone(path)
        self.assertEqual(path[0], (1, 0))
        self.assertEqual(path[-1], (3, 4))
        self.assertTrue(valid(MAZE, path, diagonal=False))
        self.assertEqual(len(path) - 1, 12)

    def test_trivial_and_impossible(self):
        self.assertEqual(N.bfs(MAZE, (1, 0), (1, 0)), [(1, 0)])
        self.assertIsNone(N.bfs(MAZE, (1, 0), (0, 0)), "goal inside a wall")
        sealed = grid(["...#..",
                       "...#..",
                       "...#.."])
        self.assertIsNone(N.bfs(sealed, (0, 0), (5, 0)))

    def test_shortest_on_open_grid(self):
        path = N.bfs(empty(8, 6), (0, 0), (7, 5))
        self.assertEqual(len(path) - 1, 12)


class Task03_Dijkstra(unittest.TestCase):
    """Task 3 - dijkstra (lesson 1)"""

    def test_open_grid(self):
        path, cost = N.dijkstra(empty(5, 5), (0, 0), (4, 4))
        self.assertAlmostEqual(cost, 4 * math.sqrt(2))
        self.assertEqual(path, [(0, 0), (1, 1), (2, 2), (3, 3), (4, 4)])

    def test_round_a_wall(self):
        path, cost = N.dijkstra(WALL, (2, 2), (7, 2))
        self.assertTrue(valid(WALL, path, True))
        self.assertAlmostEqual(cost, N.path_cost(path))
        self.assertAlmostEqual(cost, 5 + 3 * math.sqrt(2), places=6)

    def test_terrain_costs(self):
        cells = empty(5, 3)
        cost = [[1, 1, 1, 1, 1],
                [1, 1, 10, 1, 1],
                [1, 1, 1, 1, 1]]
        path, total = N.dijkstra(cells, (0, 1), (4, 1), cost=cost, diagonal=False)
        self.assertNotIn((2, 1), path, "the expensive cell should be avoided")
        self.assertAlmostEqual(total, 6.0)
        path, total = N.dijkstra(cells, (0, 1), (4, 1), diagonal=False)
        self.assertAlmostEqual(total, 4.0)

    def test_impossible(self):
        sealed = grid(["...#..", "...#..", "...#.."])
        self.assertEqual(N.dijkstra(sealed, (0, 0), (5, 0)), (None, math.inf))


class Task04_Heuristic(unittest.TestCase):
    """Task 4 - heuristic (lesson 2)"""

    def test_values(self):
        self.assertAlmostEqual(N.heuristic((0, 0), (3, 4), "manhattan"), 7)
        self.assertAlmostEqual(N.heuristic((0, 0), (3, 4), "octile"), 4 + 3 * (math.sqrt(2) - 1))
        self.assertAlmostEqual(N.heuristic((0, 0), (3, 4), "euclidean"), 5.0)
        self.assertAlmostEqual(N.heuristic((5, 1), (2, 5), "zero"), 0.0)
        self.assertAlmostEqual(N.heuristic((5, 1), (2, 5)), N.heuristic((2, 5), (5, 1), "octile"))

    def test_bad_kind(self):
        with self.assertRaises(ValueError):
            N.heuristic((0, 0), (1, 1), "chebyshev-ish")


class Task05_AStar(unittest.TestCase):
    """Task 5 - astar (lesson 2)"""

    def test_optimal_and_fewer_expansions(self):
        cells = grid(["....................",
                      "....................",
                      "........#...........",
                      "........#...........",
                      "........#...........",
                      "........#...........",
                      "........#...........",
                      "....................",
                      "...................."])
        start, goal = (2, 4), (17, 4)
        _, best = N.dijkstra(cells, start, goal)
        p1, c1, e1 = N.astar(cells, start, goal, "octile")
        p0, c0, e0 = N.astar(cells, start, goal, "zero")
        self.assertAlmostEqual(c1, best, places=6)
        self.assertAlmostEqual(c0, best, places=6)
        self.assertTrue(valid(cells, p1, True))
        self.assertAlmostEqual(N.path_cost(p1), c1)
        self.assertLess(e1, e0, "a good heuristic must expand fewer cells than none")

    def test_weighted(self):
        cells = WALL
        _, c1, e1 = N.astar(cells, (0, 3), (9, 3))
        _, c3, e3 = N.astar(cells, (0, 3), (9, 3), weight=3.0)
        self.assertGreaterEqual(c3 + 1e-9, c1)
        self.assertLessEqual(c3, 3 * c1)
        self.assertLessEqual(e3, e1)

    def test_four_connected_and_impossible(self):
        _, c, _ = N.astar(empty(6, 6), (0, 0), (5, 5), "manhattan", diagonal=False)
        self.assertAlmostEqual(c, 10.0)
        sealed = grid(["...#..", "...#..", "...#.."])
        path, cost, _ = N.astar(sealed, (0, 0), (5, 0))
        self.assertIsNone(path)
        self.assertEqual(cost, math.inf)

    def test_start_is_goal(self):
        path, cost, expanded = N.astar(empty(3, 3), (1, 1), (1, 1))
        self.assertEqual((path, cost, expanded), ([(1, 1)], 0.0, 1))


class Task06_Inflate(unittest.TestCase):
    """Task 6 - inflate (lesson 2)"""

    def test_example(self):
        cells = [[0, 0, 0], [0, 1, 0], [0, 0, 0]]
        self.assertEqual(N.inflate(cells, 1.0), [[0, 1, 0], [1, 1, 1], [0, 1, 0]])
        self.assertEqual(cells, [[0, 0, 0], [0, 1, 0], [0, 0, 0]], "do not change the input")
        self.assertEqual(N.inflate(cells, 1.5), [[1, 1, 1], [1, 1, 1], [1, 1, 1]])
        self.assertEqual(N.inflate(cells, 0.0), cells)

    def test_disc(self):
        cells = empty(9, 9)
        cells[4][4] = 1
        out = N.inflate(cells, 2.5)
        self.assertEqual(sum(map(sum, out)), 21, "a disc of radius 2.5 covers 21 cells")
        self.assertEqual(out[4][6], 1)
        self.assertEqual(out[6][6], 0)

    def test_closes_narrow_gaps(self):
        door = grid(["###.###",
                     ".......",
                     "......."])
        self.assertIsNotNone(N.bfs(door, (3, 2), (3, 0)))
        inflated = N.inflate(door, 1.0)
        self.assertEqual(inflated[2], [1, 1, 1, 1, 1, 1, 1], "a one-cell doorway closes when walls grow by 1")
        self.assertEqual(inflated[0], [0] * 7)


class Task07_Shortcut(unittest.TestCase):
    """Task 7 - line_of_sight and shortcut_path (lesson 3)"""

    def test_line_of_sight(self):
        self.assertTrue(N.line_of_sight(WALL, (0, 0), (3, 6)))
        self.assertFalse(N.line_of_sight(WALL, (2, 2), (7, 2)))
        self.assertTrue(N.line_of_sight(WALL, (2, 6), (7, 6)))
        self.assertTrue(N.line_of_sight(WALL, (5, 5), (5, 5)))
        self.assertFalse(N.line_of_sight(WALL, (2, 6), (12, 6)), "outside the grid is blocked")

    def test_shortcut(self):
        path, _ = N.dijkstra(WALL, (2, 2), (7, 2))
        short = N.shortcut_path(WALL, path)
        self.assertEqual(short[0], (2, 2))
        self.assertEqual(short[-1], (7, 2))
        self.assertLessEqual(len(short), 4)
        for a, b in zip(short, short[1:]):
            self.assertTrue(N.line_of_sight(WALL, a, b))
        self.assertLess(N.path_cost(short), N.path_cost(path))
        straight = [(0, 0), (1, 0), (2, 0), (3, 0)]
        self.assertEqual(N.shortcut_path(empty(5, 2), straight), [(0, 0), (3, 0)])
        self.assertEqual(N.shortcut_path(empty(5, 2), [(0, 0), (1, 1)]), [(0, 0), (1, 1)])


class Task08_RRT(unittest.TestCase):
    """Task 8 - rrt (lesson 3)"""

    @staticmethod
    def world():
        circles = [(4.0, 2.5, 1.6), (4.0, 7.5, 1.6), (7.0, 5.0, 1.2)]

        def free(p):
            return 0 <= p[0] <= 10 and 0 <= p[1] <= 10 and all(math.hypot(p[0] - x, p[1] - y) > r for x, y, r in circles)

        def seg(a, b):
            n = max(1, int(math.hypot(b[0] - a[0], b[1] - a[1]) / 0.05))
            return all(free((a[0] + (b[0] - a[0]) * k / n, a[1] + (b[1] - a[1]) * k / n)) for k in range(n + 1))
        return seg

    def test_finds_a_valid_path(self):
        seg = self.world()
        for seed in range(3):
            path = N.rrt(seg, (1.0, 5.0), (9.0, 5.0), (0, 10, 0, 10), random.Random(seed), step=0.5)
            self.assertIsNotNone(path)
            self.assertEqual(tuple(path[0]), (1.0, 5.0))
            self.assertEqual(tuple(path[-1]), (9.0, 5.0))
            for a, b in zip(path, path[1:]):
                self.assertTrue(seg(a, b), "every segment of the path must be collision-free")
                self.assertLessEqual(math.hypot(b[0] - a[0], b[1] - a[1]), 0.5 + 1e-9, "steps are at most `step` long")

    def test_open_space_and_failure(self):
        path = N.rrt(lambda a, b: True, (0, 0), (3, 0), (0, 5, -2, 2), random.Random(1), step=1.0, goal_bias=1.0)
        self.assertEqual([tuple(p) for p in path], [(0, 0), (1.0, 0.0), (2.0, 0.0), (3, 0)])
        wall = lambda a, b: not (min(a[0], b[0]) <= 5 <= max(a[0], b[0]))    # noqa: E731 (nothing may cross x = 5)
        self.assertIsNone(N.rrt(wall, (1, 1), (9, 1), (0, 10, 0, 2), random.Random(2), max_iter=300))


class Task09_Trapezoid(unittest.TestCase):
    """Task 9 - trapezoid_profile (lesson 3)"""

    def test_trapezoid(self):
        prof = N.trapezoid_profile(10, 1.0, 0.5, dt=0.1)
        t, s, v = prof[-1]
        self.assertAlmostEqual(t, 12.0)
        self.assertAlmostEqual(s, 10.0)
        self.assertAlmostEqual(v, 0.0)
        self.assertEqual(prof[0], (0, 0, 0))
        self.assertTrue(all(v <= 1.0 + 1e-9 for _, _, v in prof))
        mid = [p for p in prof if abs(p[0] - 6.0) < 1e-6][0]
        self.assertAlmostEqual(mid[1], 5.0, places=6)
        self.assertAlmostEqual(mid[2], 1.0, places=6)
        early = [p for p in prof if abs(p[0] - 1.0) < 1e-6][0]
        self.assertAlmostEqual(early[1], 0.25, places=6)
        self.assertAlmostEqual(early[2], 0.5, places=6)
        self.assertTrue(all(b[1] >= a[1] - 1e-12 for a, b in zip(prof, prof[1:])), "s must never decrease")

    def test_triangle_and_zero(self):
        prof = N.trapezoid_profile(0.5, 1.0, 0.5, dt=0.05)
        self.assertAlmostEqual(prof[-1][0], 2.0)
        self.assertAlmostEqual(max(v for _, _, v in prof), 0.5, places=6)
        self.assertEqual(N.trapezoid_profile(0, 1.0, 0.5), [(0.0, 0.0, 0.0)])
