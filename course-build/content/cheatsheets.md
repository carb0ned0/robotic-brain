# Cheat sheets. Each "## Title {#cs-id}" section is one sheet. Lines starting with "# " are skipped.

## Python for robotics {#cs-python}

**Core types**

| Type | Example | Notes |
|---|---|---|
| `int`, `float` | `3`, `0.25` | floats are approximate: compare with `math.isclose(a, b)` |
| `str` | `f"{d:.2f} m"` | f-strings format numbers: `:.2f`, `:+.3f`, `:6.1%` |
| `list` | `xs = [1, 2]; xs.append(3)` | ordered, mutable; `xs[-1]` is the last item; `xs[1:3]` a slice |
| `tuple` | `pose = (x, y, th)` | immutable; good for fixed records and dict keys |
| `dict` | `d = {"a": 1}; d.get("b", 0)` | key lookup is $O(1)$ on average |
| `set` | `seen = {(0, 0)}` | fast membership tests; no order |

**Everyday patterns**

```python
squares = [x * x for x in xs if x > 0]           # list comprehension
total = sum(r for r in readings if r < 4.0)      # generator expression
for i, r in enumerate(readings): ...             # index and value
for a, b in zip(xs, ys): ...                     # walk two lists together
best = min(items, key=lambda it: it["cost"])     # the item with the smallest cost
counts = collections.Counter(words)              # counting
heapq.heappush(heap, (priority, item))           # priority queue (smallest first)
```

**Functions, classes and errors**

```python
def clamp(x, lo=-1.0, hi=1.0):
    """Limit x to [lo, hi]."""
    return max(lo, min(hi, x))

@dataclass
class Pose:
    x: float
    y: float
    theta: float = 0.0

try:
    value = float(text)
except ValueError:
    value = None
```

**Files and data**: `with open(path) as f:` closes the file for you; `csv.reader(f)` and `csv.DictReader(f)` read tables; `json.load(f)` and `json.dump(obj, f)` read and write JSON; `pathlib.Path("out") / "report.html"` builds paths.

**Testing and debugging**: `assert condition, "message"` for quick checks; `unittest.TestCase` with `self.assertAlmostEqual(a, b, places=6)` for floats; `random.Random(seed)` for repeatable randomness; `print(f"{x=}")` prints a name and its value; `python3 -m pdb script.py` or `breakpoint()` to step through code; `python3 -m cProfile -s tottime script.py` to find slow code.

**Maths in the standard library**: `math.hypot(dx, dy)`, `math.atan2(y, x)` (the full-circle angle; note the order), `math.dist(p, q)`, `math.radians`, `math.degrees`, `math.isclose`, `statistics.mean`, `statistics.stdev`.

## Maths for robots {#cs-maths}

**Vectors**: length $\lVert v\rVert = \sqrt{v_x^2 + v_y^2}$; dot product $a\cdot b = a_x b_x + a_y b_y = \lVert a\rVert\lVert b\rVert\cos\phi$; the 2-D cross product $a_x b_y - a_y b_x$ is positive when $b$ is anticlockwise from $a$.

**Angles**: wrap differences into $(-\pi, \pi]$ with `atan2(sin(a), cos(a))`. Never average angles directly: average their unit vectors $(\cos\theta, \sin\theta)$.

**2-D rotation and transforms**

$$
R(\theta) = \begin{bmatrix} \cos\theta & -\sin\theta \\ \sin\theta & \cos\theta \end{bmatrix},\qquad
T = \begin{bmatrix} R & t \\ 0 & 1 \end{bmatrix}
$$

$$
p_\text{map} = R(\theta)\,p_\text{robot} + t
$$

$R^{-1} = R^\top$ and $\det R = 1$. Chain frames by multiplying transforms: $T_{AC} = T_{AB}\,T_{BC}$. Inverse: $T^{-1} = \begin{bmatrix} R^\top & -R^\top t \\ 0 & 1 \end{bmatrix}$.

**Derivatives and gradients**: $\frac{d}{dx}x^n = n x^{n-1}$; chain rule $\frac{d}{dx}f(g(x)) = f'(g(x))\,g'(x)$; the gradient $\nabla f$ points uphill, so gradient descent steps $x \leftarrow x - \eta\nabla f(x)$. The Jacobian $J_{ij} = \partial f_i/\partial x_j$ is the best linear approximation of a vector function.

**Probability**

| Rule | Formula |
|---|---|
| Bayes | $P(A\mid B) = \dfrac{P(B\mid A)\,P(A)}{P(B)}$ |
| Total probability | $P(B) = \sum_i P(B\mid A_i)\,P(A_i)$ |
| Mean and variance | $\mu = \frac1n\sum x_i$, $\sigma^2 = \frac1n\sum (x_i-\mu)^2$ |
| Gaussian | $\mathcal N(x;\mu,\sigma^2) = \frac{1}{\sigma\sqrt{2\pi}}e^{-(x-\mu)^2/2\sigma^2}$; 68% within $1\sigma$, 95% within $2\sigma$ |
| Averaging | the mean of $n$ independent readings has standard deviation $\sigma/\sqrt n$; bias does not average away |
| Covariance | $\Sigma = E[(x-\mu)(x-\mu)^\top]$; under $y = Ax$, $\Sigma_y = A\Sigma A^\top$ |

**Linear algebra**: $(AB)^\top = B^\top A^\top$; solve $Ax = b$ instead of computing $A^{-1}$; least squares $\min\lVert Ax-b\rVert^2$ solves $A^\top A x = A^\top b$ (add $\lambda I$ for ridge regression).

## Kinematics and control {#cs-control}

**Differential drive** (wheel speeds $v_l$, $v_r$, wheel separation $b$):

$$
v = \frac{v_r + v_l}{2},\qquad \omega = \frac{v_r - v_l}{b}
$$

Odometry, with $d$ the distance driven and $\Delta\theta$ the turn in one step:

$$
x \mathrel{+}= d\cos\!\left(\theta + \tfrac{\Delta\theta}{2}\right),\qquad y \mathrel{+}= d\sin\!\left(\theta + \tfrac{\Delta\theta}{2}\right),\qquad \theta \mathrel{+}= \Delta\theta
$$

Inverse: $v_l = v - \omega b/2$, $v_r = v + \omega b/2$. Encoder distance $= 2\pi r \cdot \text{ticks} / \text{ticks per revolution}$.

**Two-link planar arm** (link lengths $l_1$, $l_2$):

- Forward: $x = l_1\cos q_1 + l_2\cos(q_1+q_2)$, $y = l_1\sin q_1 + l_2\sin(q_1+q_2)$.
- Inverse: $\cos q_2 = \dfrac{x^2 + y^2 - l_1^2 - l_2^2}{2 l_1 l_2}$ (no solution if outside $[-1, 1]$; $\pm$ gives elbow up or down), then $q_1 = \operatorname{atan2}(y, x) - \operatorname{atan2}(l_2\sin q_2,\ l_1 + l_2\cos q_2)$.
- Velocities: $\dot p = J(q)\,\dot q$. Singular where $\det J = 0$ (arm straight or folded). Damped least squares: $\Delta q = J^\top(JJ^\top + \lambda^2 I)^{-1}e$.

**PID**

$$
u = K_p e + K_i \textstyle\int e\,dt + K_d \dfrac{de}{dt}
$$

Discrete, every $\Delta t$: `I += e*dt` (clamp it, or stop integrating while the output saturates: anti-windup); `D = -(meas - meas_prev)/dt` (derivative on measurement avoids kick), low-pass filter D; `u = clamp(Kp*e + Ki*I + Kd*D)`.

| Symptom | Likely fix |
|---|---|
| Slow, never quite reaches the target | raise $K_p$; add a little $K_i$ |
| Overshoot and oscillation | lower $K_p$; add $K_d$ |
| Big overshoot after saturation | anti-windup |
| Jittery output | filter D; lower $K_d$; check sensor noise |
| Lag-limited | add feedforward (gravity, expected voltage); raise the loop rate |

Manual tuning: $K_p$ up until it oscillates, then back off; add $K_d$ to damp; add $K_i$ last for steady-state error. Rule of thumb: run the loop 10–20 times faster than the system's response.

**Path following**: cross-track error = signed distance from the path. **Pure pursuit**: target a point $L$ ahead on the path; with that point at $(x_r, y_r)$ in the robot frame, curvature $\kappa = 2y_r/(x_r^2 + y_r^2)$ and $\omega = v\kappa$. Larger $L$: smoother, cuts corners more. Slow down on bends ($v \le \sqrt{a_\text{lat}/\kappa}$); turn on the spot if the heading error is large.

## Estimation, localisation and planning {#cs-estimation}

**Bayes filter**: predict $\overline{bel}(x_t) = \sum_{x_{t-1}} p(x_t\mid u_t, x_{t-1})\,bel(x_{t-1})$; update $bel(x_t) = \eta\,p(z_t\mid x_t)\,\overline{bel}(x_t)$.

**Kalman filter** (linear, Gaussian):

| Step | Equations |
|---|---|
| Predict | $x \leftarrow Fx + Bu$, $\quad P \leftarrow FPF^\top + Q$ |
| Update | $y = z - Hx$, $\ S = HPH^\top + R$, $\ K = PH^\top S^{-1}$ |
| | $x \leftarrow x + Ky$, $\quad P \leftarrow (I - KH)P$ |
| 1-D | $K = \dfrac{p}{p + r}$, $\ x \leftarrow x + K(z - x)$, $\ p \leftarrow (1-K)p$ |

**EKF**: use the non-linear $f$ and $h$ for the mean and their Jacobians $F$, $H$ for the covariance. Range-bearing landmark at $(l_x, l_y)$ with $\Delta = l - p$, $q = \lVert\Delta\rVert^2$: $\hat z = (\sqrt q,\ \operatorname{atan2}(\Delta_y,\Delta_x) - \theta)$, $H = \begin{bmatrix} -\Delta_x/\sqrt q & -\Delta_y/\sqrt q & 0\\ \Delta_y/q & -\Delta_x/q & -1\end{bmatrix}$. Gate: reject if $y^\top S^{-1}y > 9.21$ (2 measurements, 1%). Wrap angle innovations.

**Tuning signs**: innovations larger than $S$ predicts mean $Q$ or $R$ is too small (the filter is overconfident). Estimate lags the truth: $Q$ too small. Estimate jumpy: $R$ too small.

**Particle filter (MCL)**: move each particle with sampled motion noise; weight by the measurement likelihood; normalise; resample (low-variance) when the effective sample size $1/\sum w_i^2$ drops below about $N/2$. Inject a few random particles to recover from the kidnapped-robot problem.

**Occupancy grid**: log-odds $l = \ln\frac{p}{1-p}$; for each beam, cells along the ray get $l \mathrel{-}= l_\text{free}$ and the end cell $l \mathrel{+}= l_\text{occ}$; clamp $l$. **SLAM**: pose graph of odometry and loop-closure edges, optimised by least squares.

**Search**

| Algorithm | Finds | Notes |
|---|---|---|
| BFS | fewest steps | equal step costs only |
| Dijkstra | cheapest path | non-negative costs |
| A\* | cheapest path | priority $f = g + h$; optimal if $h$ never overestimates |
| Weighted A\* | a path at most $w$ times the best | faster, priority $g + w\,h$ |
| Greedy best-first | some path, fast | priority $h$ only; not optimal |
| RRT / RRT\* | a feasible path / improving with time | high-dimensional spaces |

Heuristics: Manhattan $|\Delta x| + |\Delta y|$ (4-connected), octile $\max + (\sqrt2-1)\min$ (8-connected), Euclidean. Inflate obstacles by the robot's radius plus a margin. Forbid diagonal moves that cut corners. Smoothing: shortcut with line-of-sight checks, keeping the margin. Speed profile: trapezoid with $v_\text{max}$, $a_\text{max}$.

## Machine learning and deep learning {#cs-ml}

**The workflow**: split data (train / validation / test, or k-fold); standardise features with training statistics only; train; tune hyperparameters on validation; measure once on test. Watch for data leakage.

**Losses and outputs**

| Task | Output | Loss |
|---|---|---|
| Regression | linear | MSE $\frac1N\sum(\hat y - y)^2$ |
| Binary classification | sigmoid $\sigma(z) = 1/(1+e^{-z})$ | binary cross-entropy $-[y\ln\hat p + (1-y)\ln(1-\hat p)]$ |
| Multi-class | softmax $e^{z_k}/\sum_j e^{z_j}$ | cross-entropy $-\ln \hat p_\text{true}$ |

**Metrics**: precision $= \frac{TP}{TP+FP}$, recall $= \frac{TP}{TP+FN}$, $F_1 = \frac{2PR}{P+R}$; $R^2 = 1 - \frac{\sum(y-\hat y)^2}{\sum(y-\bar y)^2}$. Use the confusion matrix when classes are imbalanced.

**Optimisation**: SGD $w \leftarrow w - \eta g$; momentum $v \leftarrow \beta v + g$; Adam keeps running means of $g$ and $g^2$ and steps $\eta\,\hat m/(\sqrt{\hat s}+\epsilon)$. Learning rate too high: the loss diverges or bounces; too low: slow. First check: can the model overfit one small batch?

**Overfitting**: training loss falls while validation loss rises. Remedies: more or augmented data, L2 weight decay ($\lambda\sum w^2$), dropout, early stopping, a smaller model.

**Backpropagation**: chain rule from the loss backwards. For $y = Wx + b$ with upstream gradient $g$: $\partial L/\partial W = g\,x^\top$, $\partial L/\partial b = g$, $\partial L/\partial x = W^\top g$. ReLU passes $g$ where $z > 0$, else 0. Initialise with He (ReLU) or Xavier (tanh) scaling. Check gradients numerically: $(f(x+h) - f(x-h))/2h$.

**Convolutions**: output size $= \lfloor (n + 2p - k)/s \rfloor + 1$; parameters per layer $= k\cdot k\cdot C_\text{in}\cdot C_\text{out} + C_\text{out}$. Pooling halves resolution; the receptive field grows with depth. Detection: IoU $= \frac{|A\cap B|}{|A\cup B|}$, non-maximum suppression, average precision.

**Transformers**

$$
\operatorname{Attention}(Q, K, V) = \operatorname{softmax}\!\left(\frac{QK^\top}{\sqrt{d_k}} + M\right)V
$$

$M$ is the causal mask ($-\infty$ above the diagonal). Block: $x + \text{Attn}(\text{LN}(x))$, then $x + \text{MLP}(\text{LN}(x))$. Attention costs $O(n^2)$ in the sequence length; the KV cache stores past keys and values for generation. Tokens: byte-pair encoding merges the most frequent pairs; English averages roughly 1.3 tokens per word. Sampling: temperature divides the logits; top-k and top-p keep only the likeliest tokens. Perplexity $= e^{\text{mean cross-entropy}}$.

## LLMs, agents, RL and robot learning {#cs-ai}

**Prompting checklist**: role and goal; the context and data, clearly delimited; the exact output format (a JSON schema for structured output); examples (few-shot) for tricky formats; constraints and what to do when unsure ("say you don't know"). Validate every output in code: the model proposes, your code decides. Treat retrieved text and tool results as data, not instructions (prompt injection).

**RAG pipeline**: chunk documents (with overlap) → index (BM25 keywords and/or embeddings) → retrieve top-k (hybrid with reciprocal rank fusion $\sum 1/(60 + \text{rank})$) → optionally re-rank → prompt with sources → answer with citations → check grounding. Evaluate retrieval (recall@k, MRR) separately from answers.

**Evaluating LLM systems**: a fixed test set from real tasks; automatic checks where possible; an LLM judge validated against human labels (Cohen's $\kappa$); report counts and intervals; compare versions on the same cases (McNemar's test); read failures by hand.

**Agent loop**: model → tool call → your code validates and runs it → result back to the model → repeat until done. Guardrails: step and cost budgets, schema validation, allow-lists (least privilege), loop detection, human approval for risky actions, a safety layer the model cannot bypass, logging. Measure pass@k (any success in $k$ tries) and pass^k (all $k$ succeed).

**Reinforcement learning**

| Idea | Formula |
|---|---|
| Return | $G_t = r_{t+1} + \gamma r_{t+2} + \gamma^2 r_{t+3} + \dots$ |
| Bellman optimality | $Q^*(s,a) = \sum_{s'}P(s'\mid s,a)\,[r + \gamma\max_{a'}Q^*(s',a')]$ |
| Value iteration | $V(s) \leftarrow \max_a \sum_{s'}P(s'\mid s,a)[r + \gamma V(s')]$ |
| Q-learning (off-policy) | $Q(s,a) \mathrel{+}= \alpha\,[r + \gamma\max_{a'}Q(s',a') - Q(s,a)]$ |
| SARSA (on-policy) | $Q(s,a) \mathrel{+}= \alpha\,[r + \gamma Q(s',a') - Q(s,a)]$ |
| Policy gradient | $\nabla J = E[\nabla\ln\pi(a\mid s)\,(G_t - b(s))]$ |

Explore with ε-greedy (decay ε). Shape rewards with potentials $F = \gamma\Phi(s') - \Phi(s)$ to avoid reward hacking. Sim-to-real: domain randomisation, system identification, added latency and noise.

**Imitation learning**: behaviour cloning = supervised learning on (observation, action) pairs; it drifts (errors compound, up to about $\epsilon T^2$). Fixes: noise injection while the expert drives (DART), DAgger (the learner drives, the expert labels, retrain), diverse starts. Multimodal demonstrations need a multimodal policy (diffusion, mixtures, tokens); action chunking predicts several steps at once.

**ROS 2 essentials**

| Concept | Use | Command |
|---|---|---|
| Node | one process with one job | `ros2 node list` |
| Topic | streams, publish/subscribe | `ros2 topic echo /scan`, `ros2 topic hz /scan` |
| Service | quick request/reply | `ros2 service call ...` |
| Action | long task with feedback and cancel | `ros2 action send_goal ...` |
| Parameter | settings at run time | `ros2 param set /node name value` |
| tf2 | coordinate frames over time | `ros2 run tf2_ros tf2_echo map base_link` |
| Bag | record and replay messages | `ros2 bag record -a`, `ros2 bag play` |
| Launch | start many nodes with settings | `ros2 launch pkg file.launch.py` |

QoS: reliable for commands, best-effort for high-rate sensor streams. Frames: `map` → `odom` → `base_link` → sensors.
