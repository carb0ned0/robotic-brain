"""Tests for Project 15. Run them with:  python3 check.py p15"""
import math
import random
import unittest

import rl as R
from robolib.rlenv import GridWorld

UP, RIGHT, DOWN, LEFT = 0, 1, 2, 3


class Task01_Returns(unittest.TestCase):
    """Task 1 - discounted_return and returns_to_go (lesson 1)"""

    def test_examples(self):
        self.assertAlmostEqual(R.discounted_return([1, 1, 1], 0.5), 1.75)
        self.assertEqual(R.discounted_return([], 0.9), 0.0)
        self.assertAlmostEqual(R.discounted_return([0, 0, 10], 0.9), 8.1)
        self.assertEqual(R.returns_to_go([1, 1, 1], 0.5), [1.75, 1.5, 1.0])
        self.assertEqual(R.returns_to_go([], 0.5), [])

    def test_consistent(self):
        rs = [-0.1, -0.1, 3.0, -0.1, 10.0]
        g = R.returns_to_go(rs, 0.95)
        self.assertAlmostEqual(g[0], R.discounted_return(rs, 0.95))
        self.assertAlmostEqual(g[2], R.discounted_return(rs[2:], 0.95))


class Task02_Episode(unittest.TestCase):
    """Task 2 - run_episode (lesson 1)"""

    def test_safe_route(self):
        env = GridWorld()
        route = {21: UP, 14: RIGHT, 15: RIGHT, 16: RIGHT, 17: RIGHT, 18: RIGHT, 19: RIGHT, 20: DOWN}
        states, actions, rewards = R.run_episode(env, lambda s: route[s])
        self.assertEqual(states, [21, 14, 15, 16, 17, 18, 19, 20])
        self.assertEqual(actions, [UP] + [RIGHT] * 6 + [DOWN])
        self.assertEqual(len(rewards), 8)
        self.assertAlmostEqual(sum(rewards), 10 - 0.7)

    def test_fall_and_limit(self):
        states, actions, rewards = R.run_episode(GridWorld(), lambda s: RIGHT)
        self.assertEqual((states, rewards), ([21], [-10.0]))
        states, actions, rewards = R.run_episode(GridWorld(), lambda s: LEFT, max_steps=7)
        self.assertEqual(len(states), 7, "stops after max_steps")
        self.assertEqual(set(states), {21})


class Task03_ValueIteration(unittest.TestCase):
    """Task 3 - value_iteration (lesson 2)"""

    def test_deterministic_values(self):
        env = GridWorld()
        V, sweeps = R.value_iteration(env, gamma=0.95)
        self.assertEqual(V[20], 10.0, "one step from the goal: +10")
        self.assertAlmostEqual(V[19], -0.1 + 0.95 * 10)
        self.assertAlmostEqual(V[env.start], 6.38, places=2)
        self.assertEqual(V[22], 0.0, "terminal states keep 0")
        self.assertEqual(V[3], 0.0, "walls keep 0")
        self.assertLess(sweeps, 50)

    def test_slip_lowers_values(self):
        V0, _ = R.value_iteration(GridWorld(slip=0.0))
        V2, n2 = R.value_iteration(GridWorld(slip=0.2))
        self.assertAlmostEqual(V2[21], 2.59, places=2)
        self.assertTrue(all(b <= a + 1e-9 for a, b in zip(V0, V2)))

    def test_bellman_holds(self):
        env = GridWorld(slip=0.1)
        V, _ = R.value_iteration(env, tol=1e-9)
        for s in range(env.n_states):
            if not (env.is_terminal(s) or env.is_wall(s)):
                self.assertAlmostEqual(V[s], max(R.q_value(env, V, s, a, 0.95) for a in range(4)), places=6)


class Task04_Policies(unittest.TestCase):
    """Task 4 - greedy_policy and policy_evaluation (lesson 2)"""

    def test_greedy_policy_moves_away_from_edge_when_slippery(self):
        env0, env2 = GridWorld(), GridWorld(slip=0.2)
        pi0 = R.greedy_policy(env0, R.value_iteration(env0)[0])
        pi2 = R.greedy_policy(env2, R.value_iteration(env2)[0], 0.95)
        self.assertEqual(pi0[14:20], [RIGHT] * 6, "no slip: drive along the edge")
        self.assertEqual(pi2[15], UP, "slippery: keep away from the edge")
        self.assertEqual(pi0[22], 0)
        self.assertEqual(pi0[3], 0)

    def test_evaluation_matches_optimal(self):
        env = GridWorld(slip=0.1)
        V, _ = R.value_iteration(env, tol=1e-9)
        pi = R.greedy_policy(env, V)
        Vpi = R.policy_evaluation(env, pi, tol=1e-9)
        for a, b in zip(V, Vpi):
            self.assertAlmostEqual(a, b, places=5)

    def test_bad_policy(self):
        env = GridWorld()
        Vpi = R.policy_evaluation(env, [RIGHT] * env.n_states)
        self.assertEqual(Vpi[21], -10.0, "right from the start: straight off the edge")
        self.assertAlmostEqual(Vpi[20], -0.1 / (1 - 0.95), places=4, msg="stuck against the wall forever")
        always_left = R.policy_evaluation(env, [LEFT] * env.n_states, tol=1e-9)
        self.assertAlmostEqual(always_left[0], -0.1 / (1 - 0.95), places=4)


class Task05_EpsilonGreedy(unittest.TestCase):
    """Task 5 - epsilon_greedy (lesson 3)"""

    def test_exploit_and_ties(self):
        rng = random.Random(1)
        self.assertEqual(R.epsilon_greedy([0.1, 0.5, 0.5, -1], 0.0, rng), 1)

    def test_random_number_order(self):
        rng, ref = random.Random(7), random.Random(7)
        got = [R.epsilon_greedy([0, 3, 1, 2], 0.5, rng) for _ in range(50)]
        want = []
        for _ in range(50):
            want.append(ref.randrange(4) if ref.random() < 0.5 else 1)
        self.assertEqual(got, want)

    def test_explore_rate(self):
        rng = random.Random(3)
        picks = [R.epsilon_greedy([0, 0, 9, 0], 0.2, rng) for _ in range(4000)]
        self.assertAlmostEqual(picks.count(2) / 4000, 0.8 + 0.2 / 4, delta=0.03)


class Task06_QLearning(unittest.TestCase):
    """Task 6 - q_learning (lesson 3)"""

    def test_learns(self):
        env = GridWorld(seed=1)
        Q, returns = R.q_learning(env, episodes=400, seed=0)
        self.assertEqual(len(returns), 400)
        self.assertLess(sum(returns[:50]) / 50, 0)
        self.assertGreater(sum(returns[-50:]) / 50, 8)
        greedy = [q.index(max(q)) for q in Q]
        states, _, rewards = R.run_episode(GridWorld(), lambda s: greedy[s])
        self.assertEqual(rewards[-1], 10.0)

    def test_first_update(self):
        Q, returns = R.q_learning(GridWorld(seed=0), episodes=1, alpha=1.0, eps_start=0.0, eps_end=0.0)
        # with eps 0 and all-zero Q the first action is 0 (up): target -0.1 + 0.95 * 0
        self.assertEqual(len(returns), 1)
        self.assertAlmostEqual(Q[21][UP], -0.1)

    def test_terminal_target(self):
        Q2, _ = R.q_learning(GridWorld(layout=["SXG"], seed=0), episodes=30, alpha=1.0, seed=2)
        self.assertEqual(Q2[0][RIGHT], -10.0, "falling ends the episode: no bootstrapping from the edge")


class Task07_Evaluate(unittest.TestCase):
    """Task 7 - evaluate_policy (lesson 3)"""

    def test_counts(self):
        env = GridWorld()
        route = [UP] * env.n_states
        for s in range(14, 20):
            route[s] = RIGHT
        route[20] = DOWN
        ev = R.evaluate_policy(env, route, episodes=10)
        self.assertEqual(ev["success"], 1.0)
        self.assertEqual(ev["fell"], 0.0)
        self.assertEqual(ev["mean_steps"], 8)
        self.assertAlmostEqual(ev["mean_return"], 9.3)
        ev = R.evaluate_policy(GridWorld(), [RIGHT] * env.n_states, episodes=5)
        self.assertEqual((ev["success"], ev["fell"], ev["mean_return"]), (0.0, 1.0, -10.0))

    def test_slippery_edge_is_risky(self):
        env = GridWorld(slip=0.2, seed=4)
        route = [UP] * env.n_states
        for s in range(14, 20):
            route[s] = RIGHT
        route[20] = DOWN
        ev = R.evaluate_policy(env, route, episodes=300)
        self.assertGreater(ev["fell"], 0.3, "hugging the edge on a slippery floor often ends badly")


class Task08_CartPole(unittest.TestCase):
    """Task 8 - cartpole_step (lesson 4)"""

    def test_one_step(self):
        s = R.cartpole_step((0.0, 0.0, 0.0, 0.0), 1)
        self.assertEqual(s[0], 0.0)
        self.assertEqual(s[2], 0.0)
        self.assertAlmostEqual(s[1], 0.02 * 9.7561, places=4)
        self.assertAlmostEqual(s[3], 0.02 * -14.6341, places=4)

    def test_gravity_and_symmetry(self):
        s = (0.1, 0.2, 0.05, -0.3)
        a, b = R.cartpole_step(s, 1), R.cartpole_step(tuple(-v for v in s), 0)
        for x, y in zip(a, b):
            self.assertAlmostEqual(x, -y)
        s = (0.0, 0.0, 0.05, 0.0)
        for _ in range(10):
            s = R.cartpole_step(s, 1 if _ % 2 else 0)
        self.assertGreater(s[2], 0.05, "a leaning pole falls further without help")

    def test_env_episode_ends(self):
        env = R.CartPole(seed=0)
        env.reset()
        n, done = 0, False
        while not done:
            _, r, done = env.step(1)
            n += 1
        self.assertLess(n, 40, "always pushing right drops the pole quickly")


class Task09_Policy(unittest.TestCase):
    """Task 9 - LinearPolicy (lesson 4)"""

    def test_probabilities_and_gradient(self):
        p = R.LinearPolicy()
        self.assertEqual(p.w, [0.0] * 5)
        self.assertEqual(p.prob_right((1, 2, 3, 4)), 0.5)
        p.w = [0.0, 0.0, 10.0, 0.0, 0.0]
        self.assertAlmostEqual(p.prob_right((0, 0, 0.1, 0)), R.sigmoid(1.0))
        g = p.grad_log_prob((0, 0, 0.1, 0), 1)
        self.assertAlmostEqual(g[2], (1 - R.sigmoid(1.0)) * 0.1)
        self.assertAlmostEqual(g[4], 1 - R.sigmoid(1.0))
        self.assertAlmostEqual(p.grad_log_prob((0, 0, 0.1, 0), 0)[4], -R.sigmoid(1.0))

    def test_gradient_numerically(self):
        p = R.LinearPolicy()
        p.w = [0.3, -0.2, 1.5, 0.7, 0.1]
        s, h = (0.2, -0.4, 0.05, 0.3), 1e-6
        for a in (0, 1):
            g = p.grad_log_prob(s, a)
            for i in range(5):
                p.w[i] += h
                up = math.log(p.prob_right(s) if a else 1 - p.prob_right(s))
                p.w[i] -= 2 * h
                down = math.log(p.prob_right(s) if a else 1 - p.prob_right(s))
                p.w[i] += h
                self.assertAlmostEqual(g[i], (up - down) / (2 * h), places=5)

    def test_act(self):
        p = R.LinearPolicy()
        p.w = [0, 0, 0, 0, 30.0]
        rng = random.Random(0)
        self.assertEqual({p.act((0, 0, 0, 0), rng) for _ in range(20)}, {1})


class Task10_Reinforce(unittest.TestCase):
    """Task 10 - reinforce (lesson 4)"""

    def test_learns_to_balance(self):
        policy, lengths = R.reinforce(episodes=300, seed=0)
        self.assertEqual(len(lengths), 300)
        self.assertGreater(sum(lengths[-50:]) / 50, 2.5 * sum(lengths[:50]) / 50)
        self.assertGreater(policy.w[2], 0, "push towards the side the pole leans")
        self.assertGreater(policy.w[3], 0)

    def test_reproducible(self):
        a = R.reinforce(episodes=20, seed=3)[1]
        b = R.reinforce(episodes=20, seed=3)[1]
        self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main()
