# Project 15: Learning to balance

Nobody tells a reinforcement-learning agent what to do. It only gets a reward: +10 for reaching the charger, −10 for rolling off the loading dock, +1 for every moment a pole stays upright. From that alone it has to work out how to behave. In this project you write `rl.py`, the core algorithms of reinforcement learning, and use them on two robot problems. On a warehouse floor that can be slippery, you plan with a model (value iteration) and then learn without one (Q-learning). Then you write the physics of a cart-pole yourself and train a policy-gradient agent (REINFORCE) that learns to balance it.

**File you edit:** `rl.py` (Tasks 1–10).
**Files you can read but should not edit:** `tests/`, `solution/`, `demo.py`, and `../robolib/rlenv.py` (the gridworld and the cart-pole constants).

## The two problems

- **The warehouse floor** (`robolib.rlenv.GridWorld`). This is a 4 × 7 grid. The robot starts at S in the bottom-left corner, and the charger G is in the bottom-right corner. Between them runs the loading-dock edge X. Every move costs −0.1. With `slip > 0` the floor is slippery: with that probability, the robot slides sideways instead of going where it meant to. The shortest route runs right along the edge, and how safe that is depends on the floor.
- **The cart-pole.** A pole is hinged on a cart that can be pushed left or right with 10 N. The episode ends if the pole leans more than 12 degrees or the cart leaves the track. You write the equations of motion (Task 8), then learn to balance it.

## How to work

1. In the app, open this project's workspace and press **Run tests**. On a laptop, run `python3 check.py p15` from the `projects` folder. Every task fails at first. That is expected.
2. Work through the tasks in order. Replace each `raise NotImplementedError(...)` line with your code and run the tests again.
3. Print things as you go: `env.render(values=V)` and `env.render(policy=pi)` draw the floor as text.
4. Stuck for more than 20 minutes? Re-read the lesson section, then peek at `solution/`.

## Tasks

| Task | Lesson | What you write |
|---|---|---|
| 1 | 1 | `discounted_return` and `returns_to_go` |
| 2 | 1 | `run_episode`: run a policy and record states, actions and rewards |
| 3 | 2 | `value_iteration`: optimal values from the model with the Bellman optimality update |
| 4 | 2 | `greedy_policy` and `policy_evaluation` |
| 5 | 3 | `epsilon_greedy`: explore or exploit |
| 6 | 3 | `q_learning`: learn action values from experience, without the model |
| 7 | 3 | `evaluate_policy`: success, falls, return and steps over many episodes |
| 8 | 4 | `cartpole_step`: the physics of the cart-pole |
| 9 | 4 | `LinearPolicy`: a stochastic policy and the gradient of its log-probability |
| 10 | 4 | `reinforce`: policy-gradient learning with a baseline |

## The demo

When all ten tasks pass, run:

```console
python3 p15_rl/demo.py --open
```

In the app, press **Run demo** in the workspace. It takes about half a second. Results in the report `p15_rl/out/rl_report.html`, with the reference solution:

| Floor | Policy | Success | Fell off | Mean return | Mean steps |
|---|---|---|---|---|---|
| slip 0.0 | planned for this floor | 100% | 0% | 9.30 | 8.0 |
| slip 0.1 | planned for this floor | 95% | 5% | 7.96 | 11.2 |
| slip 0.1 | dry-floor plan (hug the edge) | 74% | 26% | 4.15 | 7.9 |
| slip 0.2 | planned for this floor | 89% | 11% | 6.67 | 12.9 |
| slip 0.2 | dry-floor plan (hug the edge) | 62% | 38% | 1.67 | 8.1 |
| slip 0.1 | Q-learning, 3 runs of 500 episodes | 86–98% | 2–6% | 6.2–7.8 | 11–31 |

The demo also shows two numbers for the cart-pole. Random pushes keep the pole up for about 21 steps (0.4 s). The three policies learned by REINFORCE in 300 episodes, acting greedily, balance for 189, 405 and 255 steps on average, out of a 500-step test.

What the numbers show:

- **The best plan depends on the risk, not just the distance.** On a dry floor the optimal route hugs the edge. On a slippery floor the same route falls off a quarter to a third of the time. The plan computed for that floor keeps one or two rows away: it takes longer and falls off far less. The report draws both plans on the floor.
- **Learning works without a model, but it costs experience.** Q-learning never sees the slip probability or the layout. After 500 episodes its policies mostly match the planned ones, but they are less polished: some take detours through states the agent rarely visited.
- **A policy gradient can learn control.** REINFORCE starts with random pushes. It ends up pushing towards the side the pole is falling, with positive weights on the angle and its rate, which is what a hand-designed controller does. Results vary from seed to seed, which is typical of RL.

## Stretch goals

- **SARSA.** Change one line of `q_learning` so that the target uses the action the agent actually takes next, not the best one. On the slippery floor, which route does SARSA learn while it is still exploring? (This is the classic "cliff walking" comparison from Sutton and Barto.)
- **Reward shaping.** Give −1 per move instead of −0.1. Does the planned route change? What if falling cost only −2?
- **Exploration schedules.** Try a fixed epsilon of 0.1, or a decay over 90% of the episodes. Plot the learning curves.
- **Balance longer.** Train REINFORCE for 1,000 episodes with a 500-step limit, or try a learning-rate schedule. Then add a hand-tuned linear controller (choose the weights yourself) and compare.
- **Sim-to-real in miniature.** Train on a cart-pole with a 0.1 kg pole, then test on poles of 0.05 kg and 0.3 kg. Then add domain randomisation, drawing the pole mass at random for each training episode. Does the policy become more robust?

## Portfolio angle

The report shows the same problem solved two ways: planning with a model and learning without one. It measures the cost of ignoring risk, and it trains a balancing policy on physics you wrote. That covers the core ideas behind RL in robotics: MDPs, the Bellman equation, exploration, policy gradients and the gap between simulation and reality. A fair résumé line: "Implemented value iteration, Q-learning and REINFORCE from scratch. Showed that risk-aware planning cuts falls on a slippery floor from 26% to 5%, and trained a policy-gradient controller that balances a simulated cart-pole for up to 10 s."
