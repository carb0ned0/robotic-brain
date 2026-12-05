"""Project 15 demo: planning and learning on a slippery warehouse floor, then learning to balance a pole.

Run it from the projects folder:
    python3 p15_rl/demo.py              uses YOUR code
    python3 p15_rl/demo.py --solution   uses the reference solution
Add --open to open the report in your browser automatically.
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from robolib import use_project                                   # noqa: E402
from robolib.plot import Figure, save_html                         # noqa: E402
from robolib.rlenv import GridWorld, MOVES                          # noqa: E402

SOLUTION = use_project(__file__)
HERE = Path(__file__).resolve().parent
OUT = HERE / "out"


def grid_figure(title, env, V, policy):
    """The floor plan: values as shading, the policy as arrows, the dock edge in red and the charger in green."""
    f = Figure(title, "", "", width=560, height=330, equal=True, legend=False)
    rows, cols = env.rows, env.cols
    cells = [[max(0.0, V[(rows - 1 - r) * cols + c]) for c in range(cols)] for r in range(rows)]
    f.grid(cells, 0, 0, 1.0, low=0.0, high=10.0, color=(255, 90, 31))
    for s in range(env.n_states):
        r, c = divmod(s, cols)
        x, y = c, rows - 1 - r
        ch = env.cell(s)
        box = [(x, y), (x + 1, y), (x + 1, y + 1), (x, y + 1)]
        if ch == "X":
            f.polygon(box, fill="rgba(214,48,49,0.55)", stroke="#d63031")
        elif ch == "G":
            f.polygon(box, fill="rgba(31,157,85,0.55)", stroke="#1f9d55")
            f.text(x + 0.32, y + 0.42, "G", size=14)
        elif ch == "#":
            f.polygon(box, fill="rgba(23,20,15,0.65)", stroke="#17140f")
        else:
            dr, dc = MOVES[policy[s]]
            f.arrow(x + 0.5 - 0.25 * dc, y + 0.5 + 0.25 * dr, 0.5 * dc, -0.5 * dr, color="#17140f", width=2)
            f.text(x + 0.06, y + 0.08, "%.1f" % V[s], size=10)
    sx, sy = env.start % cols, rows - 1 - env.start // cols
    f.circle(sx + 0.5, sy + 0.5, 0.42, stroke="#2f6fdf", width=2.5)
    return f


def moving_average(xs, n):
    return [sum(xs[max(0, i - n + 1):i + 1]) / (i + 1 - max(0, i - n + 1)) for i in range(len(xs))]


def main():
    import rl as R
    OUT.mkdir(exist_ok=True)
    figs, notes, table = [], [], [["Floor", "Policy", "Success", "Fell off", "Mean return", "Mean steps"]]

    # ---- planning with a model: value iteration on a dry and a slippery floor
    plans = {}
    for slip in (0.0, 0.1, 0.2):
        env = GridWorld(slip=slip)
        V, sweeps = R.value_iteration(env)                                    # Task 3
        pi = R.greedy_policy(env, V)                                          # Task 4
        plans[slip] = (env, V, pi, sweeps)
    figs.append(grid_figure("Value iteration, dry floor: the best route hugs the edge", *plans[0.0][:3]))
    figs.append(grid_figure("Value iteration, slippery floor (slip 0.2): it keeps away", *plans[0.2][:3]))

    edge = list(plans[0.0][2])                    # the dry-floor plan, used on slippery floors
    for slip in (0.0, 0.1, 0.2):
        env, V, pi, sweeps = plans[slip]
        for name, policy in (("planned for this floor", pi), ("dry-floor plan (hug the edge)", edge)):
            if slip == 0.0 and policy is edge:
                continue
            ev = R.evaluate_policy(GridWorld(slip=slip, seed=11), policy, episodes=1000)   # Task 7
            table.append(["slip %.1f" % slip, name, "%.0f%%" % (100 * ev["success"]), "%.0f%%" % (100 * ev["fell"]),
                          "%.2f" % ev["mean_return"], "%.1f" % ev["mean_steps"]])

    # ---- learning without a model: Q-learning
    slip = 0.1
    curves, learned = [], []
    for seed in range(3):
        Q, returns = R.q_learning(GridWorld(slip=slip, seed=100 + seed), episodes=500, seed=seed)    # Tasks 5-6
        curves.append(moving_average(returns, 25))
        learned.append([q.index(max(q)) for q in Q])
    opt = R.evaluate_policy(GridWorld(slip=slip, seed=11), plans[slip][2], episodes=1000)
    f = Figure("Q-learning on the slippery floor (slip 0.1): return per episode, average of 25",
               "episode", "return", height=320)
    for i, c in enumerate(curves):
        f.line(list(range(1, len(c) + 1)), c, label="Q-learning, seed %d" % i, color=["#ff5a1f", "#2f6fdf", "#7d756c"][i])
    f.hline(opt["mean_return"], label="value-iteration policy (%.1f)" % opt["mean_return"])
    figs.append(f)
    qsucc = []
    for i, pol in enumerate(learned):
        ev = R.evaluate_policy(GridWorld(slip=slip, seed=11), pol, episodes=1000)
        qsucc.append(round(100 * ev["success"]))
        table.append(["slip 0.1", "Q-learning, seed %d (500 episodes)" % i, "%.0f%%" % (100 * ev["success"]),
                      "%.0f%%" % (100 * ev["fell"]), "%.2f" % ev["mean_return"], "%.1f" % ev["mean_steps"]])
    same = sum(1 for s in range(plans[slip][0].n_states) if not plans[slip][0].is_terminal(s)
               and not plans[slip][0].is_wall(s) and learned[0][s] == plans[slip][2][s])
    free = sum(1 for s in range(plans[slip][0].n_states) if not plans[slip][0].is_terminal(s) and not plans[slip][0].is_wall(s))

    # ---- policy gradients on the cart-pole
    runs = [R.reinforce(episodes=300, seed=seed) for seed in range(3)]          # Tasks 8-10
    f = Figure("REINFORCE on the cart-pole: steps balanced per episode (limit 200), average of 20",
               "episode", "steps balanced", height=320)
    for i, (pol, lengths) in enumerate(runs):
        f.line(list(range(1, 301)), moving_average(lengths, 20), label="seed %d" % i, color=["#ff5a1f", "#2f6fdf", "#7d756c"][i])
    figs.append(f)

    def test(choose, n=20, limit=500, seed=7):
        env = R.CartPole(seed=seed, max_steps=limit)
        out = []
        for _ in range(n):
            s, done, t = env.reset(), False, 0
            while not done:
                s, _, done = env.step(choose(s))
                t += 1
            out.append(t)
        return out
    rng = random.Random(5)
    rand = test(lambda s: rng.randrange(2))
    greedy = [test(lambda s, p=p: 1 if p.prob_right(s) > 0.5 else 0) for p, _ in runs]

    env = R.CartPole(seed=21, max_steps=500)
    best = runs[max(range(3), key=lambda i: sum(greedy[i]))][0]
    s, angles_l, angles_r = env.reset(), [], []
    for t in range(250):
        s, _, done = env.step(1 if best.prob_right(s) > 0.5 else 0)
        angles_l.append(math.degrees(s[2]))
        if done:
            break
    env2 = R.CartPole(seed=21, max_steps=500)
    s = env2.reset()
    rr = random.Random(9)
    for t in range(250):
        s, _, done = env2.step(rr.randrange(2))
        angles_r.append(math.degrees(s[2]))
        if done:
            break
    f = Figure("Pole angle over 5 seconds: learned policy against random pushes", "time (s)", "angle (degrees)", height=300)
    f.line([0.02 * (i + 1) for i in range(len(angles_l))], angles_l, label="learned (greedy)", color="#ff5a1f")
    f.line([0.02 * (i + 1) for i in range(len(angles_r))], angles_r, label="random pushes", color="#7d756c")
    f.hline(12, label="limit (12 degrees)", color="#d63031")
    f.hline(-12, color="#d63031")
    figs.append(f)

    notes = ["Computed with rl.py (%s)." % ("the reference solution" if SOLUTION else "your code"),
             "The floor: start S (blue circle), charger G (+10), the loading-dock edge X between them (-10), every move "
             "-0.1, discount 0.95. Value iteration converged in %d, %d and %d sweeps for slip 0, 0.1 and 0.2. Values from "
             "the start: %.2f, %.2f and %.2f: the more slippery the floor, the less any plan is worth."
             % (plans[0.0][3], plans[0.1][3], plans[0.2][3], plans[0.0][1][21], plans[0.1][1][21], plans[0.2][1][21]),
             "On a dry floor the best plan drives right along the edge. On a slippery floor the same plan falls off "
             "often (see the table), and the plan computed for that floor keeps one or two rows away: it accepts a "
             "longer route for a much lower risk. The start itself is next to the edge, so even the best plan "
             "sometimes slips off on its first move.",
             "Q-learning never sees the model: it learned from %d episodes of trial and error per run. Its greedy policy "
             "(seed 0) matches value iteration's in %d of %d free cells. The learned policies reach the charger in "
             "%d-%d%% of tests, but some take longer routes or wander for a while (see the mean steps): states the agent "
             "rarely visited have poor value estimates. More episodes, or more exploration, close the gap; planning "
             "with a model needs none of this, but needs the model." % (500, same, free, min(qsucc), max(qsucc)),
             "Cart-pole: random pushes keep the pole up for %.0f steps on average (%.1f s). After 300 episodes of "
             "REINFORCE, the three learned policies, acting greedily, balance for %s steps on average over 20 tests "
             "with a 500-step limit (10 s)." % (sum(rand) / len(rand), 0.02 * sum(rand) / len(rand),
                                                ", ".join("%.0f" % (sum(g) / len(g)) for g in greedy)),
             "Learned weights (x, x_dot, theta, theta_dot, bias), seed 0: %s. Positive weights on the angle and its "
             "rate mean 'push towards the side the pole is falling', which is what a hand-designed controller does too."
             % ", ".join("%.2f" % w for w in runs[0][0].w)]
    path = save_html(OUT / "rl_report.html", figs, title="Reinforcement learning: a slippery floor and a balancing pole",
                     notes=notes, table=table, open_browser="--open" in sys.argv)
    for row in table:
        print("  %-9s %-36s %-8s %-9s %-12s %s" % tuple(row))
    print("  cart-pole: random %.0f steps; learned (greedy) %s" % (sum(rand) / len(rand), [round(sum(g) / len(g)) for g in greedy]))
    print("Report written to:", path)


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as e:
        print("Not yet! The demo needs every task finished. The first unfinished one it reached: %s" % e)
        print("Run 'python3 check.py p15' to see progress, or add --solution to see the finished report.")
