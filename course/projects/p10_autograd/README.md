# Project 10: Autograd and MLP

You will build `engine.py`: a small automatic differentiation engine in the style of PyTorch's autograd, written in plain Python. A `Value` holds a number and remembers how it was computed. Calling `backward()` on a loss walks that graph in reverse and fills in the gradient of every parameter. On top of it you will write neurons, layers and a multi-layer perceptron (MLP), two loss functions, the SGD and Adam optimizers, a training loop with mini-batches and early stopping, and a gradient checker. Then you will train a lidar obstacle classifier with your own engine, and show that its hidden layer learns something a linear model cannot.

**File you edit:** `engine.py` (Tasks 1–9).
**Files you can read but should not edit:** `tests/`, `solution/`, `demo.py`, and `../robolib/data.py`, which simulates the lidar scans.

## How to work

1. In the app, open this project's workspace and press **Run tests**. On a laptop, run `python3 check.py p10` from the `projects` folder. Every task fails at first. That is expected.
2. Work through the tasks in order: each one builds on the last. Replace each `raise NotImplementedError(...)` line with your code and run the tests again. Add `-v` on a laptop for details.
3. Try things by hand as you go. In the playground or a Python prompt: `from engine import Value`, then `a = Value(2.0); b = a * a + a; b.backward(); print(a.grad)`. The answer should be 5.0.
4. Stuck for more than 20 minutes? Re-read the lesson section, draw the graph on paper, then peek at `solution/`.

## Tasks

| Task | Lesson | What you write |
|---|---|---|
| 1 | 2 | `Value.__add__` and `Value.__mul__`, each with its local backward rule |
| 2 | 2 | subtraction, division, powers and negation, built from Task 1 where possible |
| 3 | 3 | `relu`, `tanh`, `exp` and `log` |
| 4 | 3 | `backward`: a topological sort, then the chain rule in reverse order (no recursion, so deep graphs work) |
| 5 | 3 | `Neuron`, `Layer` and `MLP`, with `parameters()` and `zero_grad()` |
| 6 | 4 | `mse_loss` and `bce_with_logits` (the numerically stable form) |
| 7 | 4 | `SGD` with momentum, and `Adam` |
| 8 | 4 | `train`: shuffled mini-batches, a validation curve, early stopping, best weights restored |
| 9 | 4 | `grad_check`: compare autograd with numerical gradients |

## The demo

When all nine tasks pass, run:

```console
python3 p10_autograd/demo.py --open
```

In the app, press **Run demo** in the workspace. Training takes one to two minutes, because your engine creates a graph node for every multiplication: this is exactly why real libraries work on whole arrays at once.

The robot's forward lidar has 16 beams over 120 degrees. A scan is labelled "obstacle" when something lies within 1.2 m and within 25 degrees of straight ahead. Side walls also make short readings, but they are not in the way. The demo trains two models with your engine, on the same 600 scans, with Adam and mini-batches of 16:

| Model | Parameters | Test accuracy (reference solution) |
|---|---|---|
| Linear (logistic regression) | 17 | 0.805 |
| MLP, one hidden layer of 8 tanh units | 145 | 0.900 |
| Always say "clear" | 0 | 0.725 |

The report in `p10_autograd/out/autograd_report.html` shows the training and validation loss curves, the table with precision and recall, and three test scans drawn around the robot. The linear model can only add up evidence from each beam on its own. The hidden layer can build features such as "short reading AND near the middle", which is what the label really depends on. Add `--solution` to see the finished report.

## Stretch goals

- **Better features beat bigger models.** Feed the linear model `1 / range` instead of the range. How close does it get to the MLP? What does that tell you about feature engineering?
- **Width and depth.** Try 4, 16 and 32 hidden units, and two hidden layers. Plot test accuracy against parameter count. Where does it stop helping on 600 scans?
- **ReLU versus tanh.** Switch the activation. Watch for dead units: count hidden units whose output is zero for every training scan.
- **A vectorised engine.** Write `Tensor`, where each node holds a list of numbers and the operations work on the whole list. Time the demo again.
- **Weight decay.** Add an `l2` argument to `Adam` and see whether validation loss improves.

## Portfolio angle

Building autograd from scratch is a classic way to show you understand what deep learning frameworks do. Put `engine.py` and the report on GitHub, with a short README that explains the topological sort in `backward` and shows the gradient check. A fair résumé line: "Built a scalar automatic differentiation engine and neural network library from scratch in Python (backprop, Adam, early stopping, gradient checking); trained a lidar obstacle classifier that beat logistic regression by 9.5 accuracy points."
