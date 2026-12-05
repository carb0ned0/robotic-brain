"""Environments for Project 15 (reinforcement learning).

GridWorld
    A small warehouse floor. The robot starts at S and must reach the charger G (+10, episode ends) without
    rolling off the loading-dock edge X (-10, episode ends), which runs between them: the shortest route
    hugs the edge, and a safer one keeps away from it. Every move costs -0.1, '#' cells are shelves
    (walls), and moving into a wall or off the map leaves the robot where it is. With slip > 0 the floor is
    slippery: with probability `slip` the robot moves in one of the two perpendicular directions instead.

    States are numbered 0 .. n_states-1 (row by row, top row first); actions are 0 up, 1 right, 2 down, 3 left.
    env.reset() -> state;  env.step(action) -> (state, reward, done)       (uses env.rng)
    env.transitions(state, action) -> list of (probability, next_state, reward, done)   (the model, for planning)

Cart-pole constants
    The classic balancing task (Barto, Sutton and Anderson, 1983). You write its physics in Task 8.
"""
import random

LAYOUT = [
    "...#...",
    ".......",
    ".......",
    "SXXXXXG",
]
ACTIONS = ["up", "right", "down", "left"]
ARROWS = ["^", ">", "v", "<"]
MOVES = [(-1, 0), (0, 1), (1, 0), (0, -1)]
STEP_REWARD, GOAL_REWARD, HAZARD_REWARD = -0.1, 10.0, -10.0

# cart-pole
GRAVITY = 9.8          # m/s^2
CART_MASS = 1.0        # kg
POLE_MASS = 0.1        # kg
HALF_LENGTH = 0.5      # m, from the pivot to the pole's centre of mass
FORCE = 10.0           # N, the push applied left or right
DT = 0.02              # s per step
X_LIMIT = 2.4          # m: the episode ends if the cart goes further from the centre
ANGLE_LIMIT = 0.2094   # rad (12 degrees): the episode ends if the pole leans further


class GridWorld:
    def __init__(self, layout=None, slip=0.0, seed=0, max_steps=100):
        self.layout = layout or LAYOUT
        self.rows, self.cols = len(self.layout), len(self.layout[0])
        self.n_states, self.n_actions = self.rows * self.cols, 4
        self.slip, self.max_steps = slip, max_steps
        self.rng = random.Random(seed)
        self.start = self._find("S")
        self.state, self.t = self.start, 0

    def _find(self, ch):
        for r, row in enumerate(self.layout):
            if ch in row:
                return r * self.cols + row.index(ch)
        raise ValueError(ch)

    def cell(self, s):
        return self.layout[s // self.cols][s % self.cols]

    def is_terminal(self, s):
        return self.cell(s) in "GX"

    def is_wall(self, s):
        return self.cell(s) == "#"

    def _move(self, s, a):
        r, c = divmod(s, self.cols)
        dr, dc = MOVES[a]
        r2, c2 = r + dr, c + dc
        if 0 <= r2 < self.rows and 0 <= c2 < self.cols and self.layout[r2][c2] != "#":
            return r2 * self.cols + c2
        return s

    def _reward(self, s2):
        ch = self.cell(s2)
        if ch == "G":
            return GOAL_REWARD, True
        if ch == "X":
            return HAZARD_REWARD, True
        return STEP_REWARD, False

    def transitions(self, s, a):
        """The model: every possible outcome of action a in state s, as (probability, next_state, reward, done)."""
        if self.is_terminal(s) or self.is_wall(s):
            return [(1.0, s, 0.0, True)]
        outcomes = [(1.0 - self.slip, a)]
        if self.slip > 0:
            outcomes += [(self.slip / 2, (a + 1) % 4), (self.slip / 2, (a + 3) % 4)]
        out = []
        for p, a2 in outcomes:
            s2 = self._move(s, a2)
            r, done = self._reward(s2)
            out.append((p, s2, r, done))
        return out

    def reset(self):
        self.state, self.t = self.start, 0
        return self.state

    def step(self, a):
        u, acc = self.rng.random(), 0.0
        for p, s2, r, done in self.transitions(self.state, a):
            acc += p
            if u < acc:
                break
        self.state = s2
        self.t += 1
        return s2, r, done or self.t >= self.max_steps

    def render(self, policy=None, values=None):
        """Text picture: arrows for a policy, or numbers for state values."""
        lines = []
        for r in range(self.rows):
            cells = []
            for c in range(self.cols):
                s = r * self.cols + c
                ch = self.cell(s)
                if ch in "#GX":
                    cells.append(ch.center(5 if values else 1))
                elif values is not None:
                    cells.append("%5.1f" % values[s])
                elif policy is not None:
                    cells.append(ARROWS[policy[s]])
                else:
                    cells.append(ch)
            lines.append(" ".join(cells))
        return "\n".join(lines)
