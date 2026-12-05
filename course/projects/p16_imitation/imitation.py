"""Project 16, part 1: learning to drive from demonstrations (Tasks 1 to 7).

Fill in each function or method. Delete the `raise NotImplementedError(...)` line and write
your code in its place. Check your work from the projects folder with:

    python3 check.py p16

A robot drives round a corridor loop. An expert (a "privileged teacher" that knows the robot's true pose)
shows it how; the robot itself sees only five range readings. You will:

- record demonstrations from the expert
- fit a policy to them by least squares (behaviour cloning) and test it honestly
- watch it fail from compounding errors, and fix that with DAgger
- condition one policy on a text instruction ("keep left"), a miniature of what vision-language-action models do
- check robot programs written by a language model before running them

Part 2, the mini-ROS message bus that runs the robot's software as nodes, is in minros.py (Tasks 8 to 10).
The world is robolib.imitsim: read its docstring first. Only the standard library is used.
"""
import ast
import builtins
import random
import re
import sys
from pathlib import Path

_root = next(p for p in Path(__file__).resolve().parents if (p / "robolib").is_dir())
if str(_root) not in sys.path:
    sys.path.append(str(_root))
from robolib.imitsim import (LANES, SPEED, DT, scan, step, crashed, lane_error, expert_action,   # noqa: E402,F401
                             start_pose, solve_linear)


# ---------------------------------------------------------------- lesson 1: behaviour cloning and DAgger

def record_demos(runs, steps=300, seed=0, spread=0.0, inject=0.0, lane=0.0):
    """Task 1 (lesson 1). Record the expert driving. Return a list of (ranges, action) pairs.

    rng = random.Random(seed). For each of `runs` runs:
      pose = start_pose(rng, spread), then move it sideways into the lane: (x, y + lane, theta)
      repeat up to `steps` times:
        ranges = scan(pose); action = expert_action(pose, lane); record (ranges, action)
        executed = action + rng.gauss(0, inject) if inject > 0, otherwise action   (noise injection)
        pose = step(pose, executed); stop this run if crashed(pose)
    The RECORDED action is always the expert's clean action, even when a noisy one is executed.
    Example: record_demos(1, steps=5) has 5 pairs; each ranges list has 5 numbers.
    """
    raise NotImplementedError("Task 1: record_demos")


def features(ranges):
    """Task 2 (lesson 1), part 1. The policy's inputs: [1.0, r1, ..., r5, 1/r1, ..., 1/r5] (11 numbers).

    Use 1 / max(r, 0.05) so that a zero range cannot divide by zero.
    Example: features([1, 2, 4, 2, 1]) == [1.0, 1, 2, 4, 2, 1, 1.0, 0.5, 0.25, 0.5, 1.0]
    """
    raise NotImplementedError("Task 2: features")


def fit_linear(X, y, lam=0.01):
    """Task 2 (lesson 1), part 2. Ridge regression: the weights w that minimise
    sum((w . x - target)^2) + lam * sum(w[j]^2 for j >= 1)        (the first weight, the bias, is not penalised)

    Solve the normal equations A w = b with solve_linear(A, b), where
      A[i][j] = sum over samples of x[i] * x[j], plus lam on the diagonal for i = j >= 1
      b[i]    = sum over samples of x[i] * target
    Example: fit_linear([[1, 0], [1, 1], [1, 2]], [1, 3, 5], lam=0) is close to [1, 2].
    """
    raise NotImplementedError("Task 2: fit_linear")


class LinearPolicy:
    """A policy: turn rate = w . features(ranges). Provided."""

    def __init__(self, w):
        self.w = list(w)

    def __call__(self, ranges):
        return sum(a * b for a, b in zip(self.w, features(ranges)))


def train_bc(data, lam=0.01):
    """Task 2 (lesson 1), part 3. Behaviour cloning: fit_linear on features(ranges) -> action for every pair,
    and return LinearPolicy(weights)."""
    raise NotImplementedError("Task 2: train_bc")


def rollout(policy, seed, steps=600, motor_noise=0.3, lane=0.0, spread=1.0):
    """Task 3 (lesson 1), part 1. Let a policy (ranges -> turn rate) drive. Return a dict:
    {"crashed": bool, "steps": steps taken, "distance": steps * SPEED * DT, "mean_error": mean of
     lane_error(pose, lane) after each step, "poses": [start pose, then the pose after each step]}

    rng = random.Random(seed); pose = start_pose(rng, spread), moved into the lane as in Task 1.
    Each step: pose = step(pose, policy(scan(pose)), rng, motor_noise); stop early if crashed(pose).
    """
    raise NotImplementedError("Task 3: rollout")


def evaluate(policy, runs=10, seed=100, **kw):
    """Task 3 (lesson 1), part 2. Run rollout(policy, seed + i, **kw) for i in range(runs). Return
    {"crash_rate": fraction that crashed, "mean_steps": mean steps, "mean_error": mean of the runs' mean_error}."""
    raise NotImplementedError("Task 3: evaluate")


def dagger(data, iterations=4, rollouts=2, seed=1, steps=300, motor_noise=0.3, lam=0.01):
    """Task 4 (lesson 1). DAgger: let the learner drive, ask the expert what it should have done, retrain.

    data = list(data)                       (copy: do not change the caller's list)
    sizes = []
    for i in range(iterations):
        policy = train_bc(data, lam)
        for j in range(rollouts):
            r = rollout(policy, seed + i * rollouts + j, steps=steps, motor_noise=motor_noise)
            add (scan(p), expert_action(p)) for every pose p in r["poses"] that has not crashed
        sizes.append(len(data))
    Return (train_bc(data, lam), sizes).
    """
    raise NotImplementedError("Task 4: dagger")


# ---------------------------------------------------------------- lesson 2: following instructions

VOCAB = ["keep", "stay", "left", "right", "middle", "in", "the", "to"]
INSTRUCTIONS = {"keep left": "left", "keep right": "right", "stay in the middle": "middle"}


def encode_instruction(text, vocab=VOCAB):
    """Task 5 (lesson 2). A bag-of-words vector: for each word in vocab, how many times it occurs in text.

    Lower-case the text and split it into words with re.findall(r"[a-z]+", ...). Unknown words are ignored.
    Example: encode_instruction("Keep LEFT, keep going") == [2.0, 0.0, 1.0, 0.0, 0.0, 0.0, 0.0, 0.0]
    """
    raise NotImplementedError("Task 5: encode_instruction")


def conditioned_features(ranges, text):
    """Task 6 (lesson 2), part 1. features(ranges) followed by encode_instruction(text): 11 + 8 = 19 numbers."""
    raise NotImplementedError("Task 6: conditioned_features")


def train_conditioned(datasets, lam=0.01):
    """Task 6 (lesson 2), part 2. One policy for several instructions.

    datasets maps instruction text -> a list of (ranges, action) pairs. Fit fit_linear on
    conditioned_features(ranges, text) -> action over every pair of every dataset (in the dict's order),
    and return the weights.
    """
    raise NotImplementedError("Task 6: train_conditioned")


def instructed_policy(w, text):
    """A policy (ranges -> turn rate) that follows the instruction `text`. Provided."""
    return lambda ranges: sum(a * b for a, b in zip(w, conditioned_features(ranges, text)))


# ---------------------------------------------------------------- lesson 3: checking code an LLM wrote

SAFE_BUILTINS = {"range", "len", "min", "max", "abs", "round"}


def check_program(source, skills):
    """Task 7 (lesson 3). Check a robot program (Python source written by a language model) before running it.

    Return a sorted list of problems, as strings, without duplicates; an empty list means the program may run.
    `skills` is a collection of function names the program may call (as well as SAFE_BUILTINS).
      - If ast.parse fails:            ["line N: syntax error"]   (N = the error's lineno), and nothing else
      - ast.Import / ast.ImportFrom:   "line N: imports are not allowed"
      - ast.Attribute:                 "line N: attribute access is not allowed"
      - ast.While:                     "line N: while loops are not allowed"
      - ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef:
                                       "line N: defining functions or classes is not allowed"
      - ast.For whose iter is not a call of the plain name range:
                                       "line N: for loops must use range()"
      - ast.Call of a plain name that is not a skill or a safe built-in:
                                       "line N: call to 'NAME' is not allowed"
      - ast.Call of anything else (not a plain name, e.g. f()()):
                                       "line N: only direct calls are allowed"
    Use ast.walk over the whole tree; N is the node's lineno. Sort the final list by line number, then by text
    (sort with key=lambda p: (int(p.split()[1].rstrip(":")), p)).
    Example: check_program("import os\\ndrive('left', 2)", {"drive"}) == ["line 1: imports are not allowed"]
    """
    raise NotImplementedError("Task 7: check_program")


class Budget(Exception):
    """Raised when a program makes too many skill calls."""


def run_program(source, skills, max_calls=50):
    """Run a checked program with only the given skills available (a dict name -> function). Provided.

    Returns the list of (skill name, args) calls made. Raises ValueError if check_program finds problems,
    and Budget if the program makes more than max_calls skill calls.
    """
    problems = check_program(source, set(skills))
    if problems:
        raise ValueError("; ".join(problems))
    calls = []

    def wrap(name, fn):
        def call(*args):
            if len(calls) >= max_calls:
                raise Budget("more than %d skill calls" % max_calls)
            calls.append((name, args))
            return fn(*args)
        return call
    env = {"__builtins__": {n: getattr(builtins, n) for n in SAFE_BUILTINS}}
    env.update({n: wrap(n, f) for n, f in skills.items()})
    exec(compile(source, "<llm program>", "exec"), env)
    return calls
