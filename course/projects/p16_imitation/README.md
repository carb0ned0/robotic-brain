# Project 16: Behaviour cloning on a mini-ROS

The newest robot brains are not programmed but taught. A person or an expert controller demonstrates the task, and a policy learns to copy it. In this project you teach a robot to drive round a corridor loop from demonstrations. You watch plain copying fail, and fix it with the two standard remedies. You condition the policy on a text instruction, check robot programs written by a language model before they run, and finally run the robot as a graph of nodes on a message bus you write, so that the shape of ROS 2 will feel familiar.

**Files you edit:** `imitation.py` (Tasks 1–7) and `minros.py` (Tasks 8–10).
**Files you can read but should not edit:** `tests/`, `solution/`, `demo.py`, and `../robolib/imitsim.py` (the world, the sensors and the expert).

## The robot and the expert

The robot drives anticlockwise round a corridor loop, 2 m wide, between the walls of a 10 m × 6 m room and an inner block. It moves at a constant 0.6 m/s and chooses only its turn rate. It sees five range readings (left, front-left, front, front-right, right). The expert is a **privileged teacher**: a pure-pursuit controller that knows the robot's true pose and steers along a lane. The learner never sees the pose, only the ranges. Simulators often provide teachers like this, which makes collecting demonstrations cheap.

## How to work

1. In the app, open this project's workspace and press **Run tests**. On a laptop, run `python3 check.py p16` from the `projects` folder. Every task fails at first. That is expected.
2. Work through the tasks in order. Replace each `raise NotImplementedError(...)` line with your code and run the tests again. In `minros.py`, every method of a task class is part of the task, including `__init__`. Its docstring lists the attributes the tests use.
3. Print as you go: `rollout(policy, seed)["poses"]` is the path the robot drove.
4. Stuck for more than 20 minutes? Re-read the lesson section, then peek at `solution/`.

## Tasks

| Task | Lesson | File | What you write |
|---|---|---|---|
| 1 | 1 | imitation.py | `record_demos`: the expert's (ranges, action) pairs, with optional noise injection |
| 2 | 1 | imitation.py | `features`, `fit_linear` (ridge regression) and `train_bc` |
| 3 | 1 | imitation.py | `rollout` and `evaluate`: test a policy honestly over many drives |
| 4 | 1 | imitation.py | `dagger`: the learner drives, the expert labels, retrain |
| 5 | 2 | imitation.py | `encode_instruction`: a bag-of-words vector for a text command |
| 6 | 2 | imitation.py | `conditioned_features` and `train_conditioned`: one policy, many instructions |
| 7 | 3 | imitation.py | `check_program`: inspect an LLM-written robot program with `ast` before running it |
| 8 | 4 | minros.py | `Bus`: topics, publish and subscribe |
| 9 | 4 | minros.py | `Executor`: a simulated clock that fires timers at fixed rates |
| 10 | 4 | minros.py | `SafetyGate`: stop the robot for obstacles ahead or a silent policy |

## The demo

When all ten tasks pass, run:

```console
python3 p16_imitation/demo.py --open
```

In the app, press **Run demo** in the workspace. It takes about a second. Results in the report `p16_imitation/out/imitation_report.html`, with the reference solution (10 test drives of up to 36 m each, 1.5 laps, with motor noise):

| Method | Training pairs | Crashed | Mean distance | Mean lane error |
|---|---|---|---|---|
| Cloning, 4 perfect demos | 1,200 | 10 of 10 | 1.9 m | 0.37 m |
| Cloning, 16 perfect demos | 4,800 | 10 of 10 | 2.2 m | 0.37 m |
| Cloning, 16 demos from varied starts | 4,800 | 7 of 10 | 21.2 m | 0.13 m |
| Cloning, 4 demos with noise injection | 1,200 | 0 of 10 | 36.0 m | 0.04 m |
| DAgger, 4 rounds from the 4 perfect demos | 2,609 | 0 of 10 | 36.0 m | 0.05 m |

What the numbers show:

- **Copying perfect demonstrations fails fast.** The expert never leaves the centre line, so the data never shows how to recover from a drift. The first small error takes the robot into states it has never seen, where its actions are worse, and the errors compound. Four times as much of the same data changes nothing.
- **The fix is the right data, not more data.** Varied starts help a little. Injecting noise while the expert drives, and recording the expert's corrections, works completely, as does DAgger. DAgger lets the learner drive and asks the expert what it should have done in the states the learner actually reached. Two rounds were enough here: mean distance over rounds 0–4 was 1.9, 5.4, 36.0, 36.0 and 36.0 m.
- **Instructions are only as good as the language behind them.** One policy follows "keep left", "keep right" and "stay in the middle" (lane errors of 0.04–0.07 m), and new wordings that share their words, such as "hug the left side". It ignores "drive near the inner wall", ending up 0.47 m from the intended lane, because none of its words appeared in training. Vision-language-action models use a pretrained language model for exactly this reason.
- **Check generated code before it moves anything.** The checker accepts a patrol program, and rejects one that imports a module, one that calls an invented `fly_to` skill and one with a `while True` loop.
- **Safety belongs in its own node.** On the mini-ROS, the cloned policy drives straight into a box it never saw in training. With the safety gate between the policy and the motors, the robot stops 0.33 m short of the box. When the policy process hangs at 8 s, the gate's watchdog stops the robot within half a second.

## Stretch goals

- **Fewer expert labels.** DAgger asks the expert about every state the learner visits. Ask only when the learner's action differs from the expert's by more than 0.3 rad/s. How many labels does that save?
- **A non-linear policy.** Replace ridge regression with k-nearest neighbours, or the tiny neural network from Project 10. Does plain cloning still fail? Does DAgger still fix it?
- **Action chunking.** Predict the next 5 turn rates at once and execute them before looking again. What happens to robustness, and to the policy's reaction time?
- **Smarter instructions.** Give `encode_instruction` a small table of synonyms ("inner" means left, "outer" means right). Then try word vectors from Project 12.
- **A real ROS 2 graph.** If you have ROS 2 installed, port `PolicyNode` and `SafetyGate` to `rclpy` nodes with the same topic names, using `geometry_msgs/Twist` and `sensor_msgs/LaserScan`.

## Portfolio angle

The report demonstrates the central problem of imitation learning, distribution shift and compounding errors, and the two standard fixes, each measured. It adds instruction conditioning, a safety check for LLM-generated code, and a node graph with a safety gate and a watchdog. That covers the robot-learning ideas behind modern foundation-model robots, along with the engineering habits that keep them safe. A fair résumé line: "Implemented behaviour cloning, noise injection and DAgger from scratch. Cut crash rate from 100% to 0% on a simulated corridor robot and ran the policy on a self-built publish–subscribe framework with a safety gate and watchdog."
