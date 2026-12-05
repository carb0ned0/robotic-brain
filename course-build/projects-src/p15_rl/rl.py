"""Project 15: reinforcement learning, from value iteration to a policy that balances a pole (Tasks 1 to 10).

Fill in each function or method. Delete the `raise NotImplementedError(...)` line and write
your code in its place. Check your work from the projects folder with:

    python3 check.py p15

You build the core algorithms of reinforcement learning and use them on two robot problems:

- returns and discounting, and running an episode
- value iteration and policy evaluation, when you have a model of the world (the warehouse gridworld)
- epsilon-greedy exploration and Q-learning, when you do not
- evaluating a policy honestly over many episodes
- the physics of a cart-pole, written by you
- a policy-gradient learner (REINFORCE) that learns to balance it

The gridworld is robolib.rlenv.GridWorld: the robot must reach the charger without rolling off the
loading-dock edge, on a floor that can be slippery. Read the docstring in robolib/rlenv.py first.
Only the standard library is used. Each docstring says exactly what to return, with an example.
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from robolib.rlenv import (GridWorld, GRAVITY, CART_MASS, POLE_MASS, HALF_LENGTH, FORCE, DT,   # noqa: E402,F401
                           X_LIMIT, ANGLE_LIMIT)


# ---------------------------------------------------------------- lesson 1: rewards, returns and episodes

def discounted_return(rewards, gamma):
    """Task 1 (lesson 1), part 1. G = r0 + gamma*r1 + gamma^2*r2 + ...

    Example: discounted_return([1, 1, 1], 0.5) == 1 + 0.5 + 0.25 == 1.75.  An empty list gives 0.0.
    """
    g = 0.0
    for r in reversed(rewards):
        g = r + gamma * g
    return g


def returns_to_go(rewards, gamma):
    """Task 1 (lesson 1), part 2. The discounted return from every time step onwards, as a list.

    out[t] = rewards[t] + gamma * out[t+1], and the last entry is just the last reward.
    Example: returns_to_go([1, 1, 1], 0.5) == [1.75, 1.5, 1.0]
    """
    out, g = [0.0] * len(rewards), 0.0
    for t in reversed(range(len(rewards))):
        g = rewards[t] + gamma * g
        out[t] = g
    return out


def run_episode(env, policy, max_steps=100):
    """Task 2 (lesson 1). Run one episode with a policy (a function: state -> action).

    s = env.reset(); then repeat: a = policy(s); s2, r, done = env.step(a); record s, a and r; s = s2;
    until done or max_steps steps. Return (states, actions, rewards): three lists of the same length, where
    states[t] is the state in which actions[t] was taken and rewards[t] is the reward that followed.
    """
    states, actions, rewards = [], [], []
    s = env.reset()
    for _ in range(max_steps):
        a = policy(s)
        s2, r, done = env.step(a)
        states.append(s)
        actions.append(a)
        rewards.append(r)
        s = s2
        if done:
            break
    return states, actions, rewards


# ---------------------------------------------------------------- lesson 2: planning with a model

def q_value(env, V, s, a, gamma):
    """The expected return of taking action a in state s and then following V (provided).

    sum over env.transitions(s, a) of  p * (r + gamma * V[s2]),  with no V[s2] term when the step ends the episode.
    """
    return sum(p * (r + (0.0 if done else gamma * V[s2])) for p, s2, r, done in env.transitions(s, a))


def value_iteration(env, gamma=0.95, tol=1e-6, max_sweeps=1000):
    """Task 3 (lesson 2). Compute the optimal state values V* with the Bellman optimality update.

    Start with V = [0.0] * env.n_states. In each sweep, for every state s in order 0 .. n_states-1 that is
    neither terminal (env.is_terminal) nor a wall (env.is_wall), set
        V[s] = max over actions a of q_value(env, V, s, a, gamma)
    updating V in place (later states in the same sweep already see the new values). Track the largest change
    in the sweep; stop after the first sweep whose largest change is below tol, or after max_sweeps.
    Return (V, sweeps), where sweeps is the number of sweeps done.
    """
    V = [0.0] * env.n_states
    for sweep in range(1, max_sweeps + 1):
        delta = 0.0
        for s in range(env.n_states):
            if env.is_terminal(s) or env.is_wall(s):
                continue
            best = max(q_value(env, V, s, a, gamma) for a in range(env.n_actions))
            delta = max(delta, abs(best - V[s]))
            V[s] = best
        if delta < tol:
            return V, sweep
    return V, max_sweeps


def greedy_policy(env, V, gamma=0.95):
    """Task 4 (lesson 2), part 1. The policy that is greedy with respect to V, as a list of actions.

    For every state, the action with the largest q_value (ties: the lowest action number). For terminal and
    wall states use action 0.
    """
    pi = []
    for s in range(env.n_states):
        if env.is_terminal(s) or env.is_wall(s):
            pi.append(0)
            continue
        qs = [q_value(env, V, s, a, gamma) for a in range(env.n_actions)]
        pi.append(qs.index(max(qs)))
    return pi


def policy_evaluation(env, policy, gamma=0.95, tol=1e-6, max_sweeps=1000):
    """Task 4 (lesson 2), part 2. The values of a FIXED policy (a list of actions), by repeated sweeps.

    Exactly like value_iteration, but instead of the max over actions use the policy's action:
        V[s] = q_value(env, V, s, policy[s], gamma)
    Return V only. (A policy that never reaches the end keeps collecting step costs: that is fine, the
    discount keeps the values finite.)
    """
    V = [0.0] * env.n_states
    for _ in range(max_sweeps):
        delta = 0.0
        for s in range(env.n_states):
            if env.is_terminal(s) or env.is_wall(s):
                continue
            v = q_value(env, V, s, policy[s], gamma)
            delta = max(delta, abs(v - V[s]))
            V[s] = v
        if delta < tol:
            break
    return V


# ---------------------------------------------------------------- lesson 3: learning by trial

def epsilon_greedy(q_row, eps, rng):
    """Task 5 (lesson 3). Choose an action from one state's Q values.

    Draw u = rng.random(). If u < eps, return rng.randrange(len(q_row)) (explore). Otherwise return the index
    of the largest value (exploit; ties: the lowest index). Use the random numbers in exactly this order.
    """
    if rng.random() < eps:
        return rng.randrange(len(q_row))
    return q_row.index(max(q_row))


def q_learning(env, episodes=500, alpha=0.5, gamma=0.95, eps_start=1.0, eps_end=0.05, decay_frac=0.6, seed=0):
    """Task 6 (lesson 3). Tabular Q-learning. Return (Q, returns).

    rng = random.Random(seed) for exploration. Q starts as env.n_states lists of env.n_actions zeros.
    Episode i (counting from 0) explores with
        eps = eps_start + (eps_end - eps_start) * min(1, i / (decay_frac * episodes))
    In each episode: s = env.reset(); until done: a = epsilon_greedy(Q[s], eps, rng); s2, r, done = env.step(a);
        target = r                              if env.is_terminal(s2)
                 r + gamma * max(Q[s2])          otherwise (also when the episode only ended by running out of time)
        Q[s][a] += alpha * (target - Q[s][a]);  s = s2.
    returns[i] is the sum of the rewards of episode i (not discounted).
    """
    rng = random.Random(seed)
    Q = [[0.0] * env.n_actions for _ in range(env.n_states)]
    returns = []
    for i in range(episodes):
        eps = eps_start + (eps_end - eps_start) * min(1.0, i / (decay_frac * episodes))
        s, done, total = env.reset(), False, 0.0
        while not done:
            a = epsilon_greedy(Q[s], eps, rng)
            s2, r, done = env.step(a)
            target = r if env.is_terminal(s2) else r + gamma * max(Q[s2])
            Q[s][a] += alpha * (target - Q[s][a])
            total += r
            s = s2
        returns.append(total)
    return Q, returns


def evaluate_policy(env, policy, episodes=200):
    """Task 7 (lesson 3). Measure a policy (a list of actions) over many episodes, without exploring.

    Use run_episode with lambda s: policy[s]. An episode is a success if its last reward is the goal reward
    (it ended on 'G'), and a fall if it ended on 'X' (check env.cell(env.state) after the episode).
    Return {"mean_return": average undiscounted return, "success": fraction of successes,
            "fell": fraction of falls, "mean_steps": average episode length}.
    """
    total = succ = fell = steps = 0
    for _ in range(episodes):
        states, actions, rewards = run_episode(env, lambda s: policy[s], env.max_steps)
        total += sum(rewards)
        steps += len(rewards)
        end = env.cell(env.state)
        succ += end == "G"
        fell += end == "X"
    return {"mean_return": total / episodes, "success": succ / episodes, "fell": fell / episodes,
            "mean_steps": steps / episodes}


# ---------------------------------------------------------------- lesson 4: policy gradients on a cart-pole

def cartpole_step(state, action):
    """Task 8 (lesson 4). One time step of the cart-pole physics. Return the new state as a tuple.

    state = (x, x_dot, theta, theta_dot): cart position (m), cart velocity, pole angle from upright (rad,
    positive = leaning right) and its angular velocity. action 1 pushes right with +FORCE, action 0 pushes
    left with -FORCE. With M = CART_MASS + POLE_MASS, l = HALF_LENGTH, m = POLE_MASS:
        temp      = (force + m * l * theta_dot**2 * sin(theta)) / M
        theta_acc = (GRAVITY * sin(theta) - cos(theta) * temp) / (l * (4/3 - m * cos(theta)**2 / M))
        x_acc     = temp - m * l * theta_acc * cos(theta) / M
    Then one Euler step of DT, using the OLD velocities for the positions:
        x += DT * x_dot;  x_dot += DT * x_acc;  theta += DT * theta_dot;  theta_dot += DT * theta_acc
    """
    x, x_dot, th, th_dot = state
    force = FORCE if action == 1 else -FORCE
    M, m, l = CART_MASS + POLE_MASS, POLE_MASS, HALF_LENGTH
    c, s = math.cos(th), math.sin(th)
    temp = (force + m * l * th_dot * th_dot * s) / M
    th_acc = (GRAVITY * s - c * temp) / (l * (4.0 / 3.0 - m * c * c / M))
    x_acc = temp - m * l * th_acc * c / M
    return (x + DT * x_dot, x_dot + DT * x_acc, th + DT * th_dot, th_dot + DT * th_acc)


class CartPole:
    """The balancing task around your physics (provided). Reward +1 for every step the pole stays up."""

    def __init__(self, seed=0, max_steps=200):
        self.rng = random.Random(seed)
        self.max_steps = max_steps
        self.state, self.t = None, 0

    def reset(self):
        self.state = tuple(self.rng.uniform(-0.05, 0.05) for _ in range(4))
        self.t = 0
        return self.state

    def step(self, action):
        self.state = cartpole_step(self.state, action)
        self.t += 1
        x, _, th, _ = self.state
        fallen = abs(x) > X_LIMIT or abs(th) > ANGLE_LIMIT
        return self.state, 1.0, fallen or self.t >= self.max_steps


def sigmoid(z):
    z = max(-30.0, min(30.0, z))
    return 1.0 / (1.0 + math.exp(-z))


class LinearPolicy:
    """A stochastic policy: push right with probability sigmoid(w . features(state))."""

    def __init__(self, n_features=5):
        """Task 9 (lesson 4), part 1. Store the weights w as a list of n_features zeros."""
        self.w = [0.0] * n_features

    @staticmethod
    def features(state):
        """The four state numbers plus a constant 1.0 (provided)."""
        return list(state) + [1.0]

    def prob_right(self, state):
        """Task 9 (lesson 4), part 2. sigmoid(sum of w[i] * features[i])."""
        return sigmoid(sum(w * f for w, f in zip(self.w, self.features(state))))

    def act(self, state, rng):
        """Task 9 (lesson 4), part 3. Return 1 if rng.random() < prob_right(state), else 0."""
        return 1 if rng.random() < self.prob_right(state) else 0

    def grad_log_prob(self, state, action):
        """Task 9 (lesson 4), part 4. The gradient of log pi(action | state) with respect to w.

        For this policy it is (action - prob_right(state)) * features[i] for every i. Return it as a list.
        """
        p = self.prob_right(state)
        return [(action - p) * f for f in self.features(state)]


def reinforce(episodes=300, lr=0.02, gamma=0.99, seed=0, max_steps=200):
    """Task 10 (lesson 4). Train a LinearPolicy on the cart-pole with REINFORCE. Return (policy, lengths).

    env = CartPole(seed=seed, max_steps=max_steps); rng = random.Random(seed + 1); policy = LinearPolicy().
    For each episode:
      1. Run it: s = env.reset(); until done: a = policy.act(s, rng); remember (s, a); s, r, done = env.step(a);
         remember r.
      2. G = returns_to_go(rewards, gamma). Normalise them (a baseline): subtract their mean and divide by
         their standard deviation (population formula; use 1.0 if it is 0).
      3. For every step t, compute g = policy.grad_log_prob(s_t, a_t) with the weights from before this
         episode's update, then add lr * G_norm[t] * g[i] to w[i]. (Compute all the gradients first, then
         change the weights.)
    lengths[i] is the number of steps episode i lasted.
    """
    env = CartPole(seed=seed, max_steps=max_steps)
    rng = random.Random(seed + 1)
    policy = LinearPolicy()
    lengths = []
    for _ in range(episodes):
        s, done = env.reset(), False
        states, actions, rewards = [], [], []
        while not done:
            a = policy.act(s, rng)
            states.append(s)
            actions.append(a)
            s, r, done = env.step(a)
            rewards.append(r)
        G = returns_to_go(rewards, gamma)
        mean = sum(G) / len(G)
        sd = math.sqrt(sum((g - mean) ** 2 for g in G) / len(G)) or 1.0
        grads = [policy.grad_log_prob(st, at) for st, at in zip(states, actions)]
        for g, gt in zip(grads, G):
            adv = (gt - mean) / sd
            for i in range(len(policy.w)):
                policy.w[i] += lr * adv * g[i]
        lengths.append(len(rewards))
    return policy, lengths
