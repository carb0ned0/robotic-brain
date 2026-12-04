"""Project 10: an automatic differentiation engine and a neural network library (Tasks 1 to 9).

Fill in each method, class or function. Delete the `raise NotImplementedError(...)`
line and write your code in its place. Check your work from the projects folder with:

    python3 check.py p10

Where you are heading: once all nine tasks pass, this trains a network in five lines.

    model = MLP(16, [12, 1], act="tanh", rng=random.Random(0))
    opt = Adam(model.parameters(), lr=0.01)
    history = train(model, X, y, bce_loss, opt, epochs=30, batch_size=32)

Every Value stores data (a float), grad (dL/d this value, starting at 0.0), _prev (a
tuple of the Values it was computed from) and _backward (a function that ADDS this
node's contribution to each input's grad, using out.grad and the local derivative).
"""
import math
import random


class Value:
    """A number that remembers how it was computed. Tasks 1 to 4 fill in its methods."""

    def __init__(self, data, _prev=()):
        self.data = float(data)
        self.grad = 0.0
        self._prev = tuple(_prev)
        self._backward = lambda: None

    def __repr__(self):
        return "Value(data=%.6g, grad=%.6g)" % (self.data, self.grad)

    # ---------------------------------------------------------------- lesson 2: arithmetic

    def __add__(self, other):
        """Task 1 (lesson 2), part 1. Return a new Value for self + other.

        `other` may be a Value or a plain number (wrap numbers in Value first). The result's
        _prev is (self, other). Its _backward adds out.grad to both inputs' grads.
        """
        other = other if isinstance(other, Value) else Value(other)
        out = Value(self.data + other.data, (self, other))

        def _backward():
            self.grad += out.grad
            other.grad += out.grad
        out._backward = _backward
        return out

    def __mul__(self, other):
        """Task 1 (lesson 2), part 2. Return a new Value for self * other.

        Its _backward adds other.data * out.grad to self.grad and self.data * out.grad to
        other.grad. __radd__ and __rmul__ (below) make 2 + v and 2 * v work too.
        """
        other = other if isinstance(other, Value) else Value(other)
        out = Value(self.data * other.data, (self, other))

        def _backward():
            self.grad += other.data * out.grad
            other.grad += self.data * out.grad
        out._backward = _backward
        return out

    def __radd__(self, other):
        return self + other

    def __rmul__(self, other):
        return self * other

    def __pow__(self, k):
        """Task 2 (lesson 2), part 1. self ** k for a plain number k (int or float).
        Local derivative: k * self.data ** (k - 1). Raise TypeError if k is a Value.
        """
        if isinstance(k, Value):
            raise TypeError("only plain-number powers are supported")
        out = Value(self.data ** k, (self,))

        def _backward():
            self.grad += k * self.data ** (k - 1) * out.grad
        out._backward = _backward
        return out

    def __neg__(self):
        """Task 2 (lesson 2), part 2. -self, built from multiplication by -1."""
        return self * -1

    def __sub__(self, other):
        """Task 2 (lesson 2), part 3. self - other, built from addition and negation."""
        return self + (-other if isinstance(other, Value) else Value(-other))

    def __rsub__(self, other):
        """Task 2 (lesson 2), part 4. other - self, where other is a plain number."""
        return Value(other) + (-self)

    def __truediv__(self, other):
        """Task 2 (lesson 2), part 5. self / other, built as self * other ** -1."""
        other = other if isinstance(other, Value) else Value(other)
        return self * other ** -1

    def __rtruediv__(self, other):
        """Task 2 (lesson 2), part 6. other / self, where other is a plain number."""
        return Value(other) * self ** -1

    # ---------------------------------------------------------------- lesson 3: functions

    def relu(self):
        """Task 3 (lesson 3), part 1. max(0, self). Local derivative: 1 if self.data > 0, else 0."""
        out = Value(max(0.0, self.data), (self,))

        def _backward():
            self.grad += (1.0 if self.data > 0 else 0.0) * out.grad
        out._backward = _backward
        return out

    def tanh(self):
        """Task 3 (lesson 3), part 2. tanh(self). Local derivative: 1 - tanh^2."""
        t = math.tanh(self.data)
        out = Value(t, (self,))

        def _backward():
            self.grad += (1 - t * t) * out.grad
        out._backward = _backward
        return out

    def exp(self):
        """Task 3 (lesson 3), part 3. e ** self. Local derivative: e ** self (the output itself)."""
        e = math.exp(self.data)
        out = Value(e, (self,))

        def _backward():
            self.grad += e * out.grad
        out._backward = _backward
        return out

    def log(self):
        """Task 3 (lesson 3), part 4. Natural log of self (self.data must be > 0, else raise
        ValueError). Local derivative: 1 / self.data."""
        if self.data <= 0:
            raise ValueError("log of a non-positive number")
        out = Value(math.log(self.data), (self,))

        def _backward():
            self.grad += out.grad / self.data
        out._backward = _backward
        return out

    def backward(self):
        """Task 4 (lesson 3). Backpropagate from this Value.

        Build a list of every Value this one depends on (including itself) in topological
        order, each node after all of its _prev inputs, with each node listed once. Set
        self.grad = 1.0, then call _backward() on every node in REVERSE order.
        Tip: deep graphs can exceed Python's recursion limit, so an explicit stack is safer
        than a recursive helper (the tests include a chain of 5,000 additions).
        """
        order, seen = [], set()
        stack = [(self, False)]
        while stack:
            node, done = stack.pop()
            if done:
                order.append(node)
                continue
            if id(node) in seen:
                continue
            seen.add(id(node))
            stack.append((node, True))
            for child in node._prev:
                if id(child) not in seen:
                    stack.append((child, False))
        self.grad = 1.0
        for node in reversed(order):
            node._backward()


# ---------------------------------------------------------------- lesson 3: networks

class Neuron:
    """Task 5 (lesson 3), part 1. One neuron with n_in inputs.

    __init__(n_in, act="tanh", rng=random): weights w = [Value(rng.gauss(0, 1 / sqrt(n_in)))
        for each input] (drawn in order), bias b = Value(0.0); act is "tanh", "relu" or
        "linear" (raise ValueError for anything else).
    __call__(x): x is a list of numbers or Values; return act(sum_i w_i * x_i + b) as a Value.
    parameters(): the list w + [b].
    """

    def __init__(self, n_in, act="tanh", rng=random):
        if act not in ("tanh", "relu", "linear"):
            raise ValueError("unknown activation %r" % (act,))
        self.w = [Value(rng.gauss(0, 1 / math.sqrt(n_in))) for _ in range(n_in)]
        self.b = Value(0.0)
        self.act = act

    def __call__(self, x):
        z = self.b
        for wi, xi in zip(self.w, x):
            z = z + wi * xi
        if self.act == "tanh":
            return z.tanh()
        if self.act == "relu":
            return z.relu()
        return z

    def parameters(self):
        return self.w + [self.b]


class Layer:
    """Task 5 (lesson 3), part 2. n_out neurons that all read the same n_in inputs.

    __init__(n_in, n_out, act="tanh", rng=random): create the neurons in order.
    __call__(x): a list of the n_out neuron outputs.
    parameters(): every neuron's parameters, neuron by neuron.
    """

    def __init__(self, n_in, n_out, act="tanh", rng=random):
        self.neurons = [Neuron(n_in, act, rng) for _ in range(n_out)]

    def __call__(self, x):
        return [n(x) for n in self.neurons]

    def parameters(self):
        return [p for n in self.neurons for p in n.parameters()]


class MLP:
    """Task 5 (lesson 3), part 3. A multi-layer perceptron.

    __init__(n_in, sizes, act="tanh", rng=random): sizes lists each layer's width, for
        example MLP(3, [8, 8, 1]) is 3 -> 8 -> 8 -> 1. Hidden layers use `act`; the LAST
        layer is always "linear" (losses add the sigmoid themselves).
    __call__(x): run the layers in order and return the last layer's list of outputs.
    parameters(): all parameters, layer by layer.
    zero_grad(): set every parameter's grad to 0.0.
    """

    def __init__(self, n_in, sizes, act="tanh", rng=random):
        dims = [n_in] + list(sizes)
        self.layers = [Layer(dims[i], dims[i + 1], act if i < len(sizes) - 1 else "linear", rng)
                       for i in range(len(sizes))]

    def __call__(self, x):
        for layer in self.layers:
            x = layer(x)
        return x

    def parameters(self):
        return [p for layer in self.layers for p in layer.parameters()]

    def zero_grad(self):
        for p in self.parameters():
            p.grad = 0.0


# ---------------------------------------------------------------- lesson 4: training well

def mse_loss(preds, targets):
    """Task 6 (lesson 4), part 1. Mean of (pred - target)^2 as a Value. preds are Values,
    targets plain numbers."""
    total = Value(0.0)
    for p, t in zip(preds, targets):
        total = total + (p - t) ** 2
    return total * (1.0 / len(preds))


def bce_with_logits(logits, targets):
    """Task 6 (lesson 4), part 2. Mean binary cross-entropy of sigmoid(logit) against 0/1
    targets, as a Value, computed stably without ever taking log(0):

        for z >= 0:  loss = z - z*y + log(1 + exp(-z))
        for z <  0:  loss = -z*y + log(1 + exp(z))

    (choose the branch with z.data; both are exact rewrites of the cross-entropy).
    """
    total = Value(0.0)
    for z, y in zip(logits, targets):
        if z.data >= 0:
            total = total + z - z * y + (1 + (-z).exp()).log()
        else:
            total = total - z * y + (1 + z.exp()).log()
    return total * (1.0 / len(logits))


class SGD:
    """Task 7 (lesson 4), part 1. Stochastic gradient descent with optional momentum.

    __init__(params, lr=0.01, momentum=0.0): keep one velocity per parameter, starting at 0.
    step(): for each parameter, v = momentum * v + grad, then data -= lr * v.
        (With momentum 0 this is plain data -= lr * grad.)
    zero_grad(): set every parameter's grad to 0.0.
    """

    def __init__(self, params, lr=0.01, momentum=0.0):
        self.params, self.lr, self.momentum = list(params), lr, momentum
        self.v = [0.0] * len(self.params)

    def step(self):
        for i, p in enumerate(self.params):
            self.v[i] = self.momentum * self.v[i] + p.grad
            p.data -= self.lr * self.v[i]

    def zero_grad(self):
        for p in self.params:
            p.grad = 0.0


class Adam:
    """Task 7 (lesson 4), part 2. The Adam optimizer.

    __init__(params, lr=0.01, beta1=0.9, beta2=0.999, eps=1e-8): m and s start at 0 for
    each parameter, and the step counter t at 0.
    step(): t += 1; for each parameter with gradient g:
        m = beta1 * m + (1 - beta1) * g
        s = beta2 * s + (1 - beta2) * g * g
        m_hat = m / (1 - beta1 ** t);  s_hat = s / (1 - beta2 ** t)
        data -= lr * m_hat / (sqrt(s_hat) + eps)
    zero_grad(): set every parameter's grad to 0.0.
    """

    def __init__(self, params, lr=0.01, beta1=0.9, beta2=0.999, eps=1e-8):
        self.params, self.lr, self.b1, self.b2, self.eps = list(params), lr, beta1, beta2, eps
        self.m = [0.0] * len(self.params)
        self.s = [0.0] * len(self.params)
        self.t = 0

    def step(self):
        self.t += 1
        for i, p in enumerate(self.params):
            g = p.grad
            self.m[i] = self.b1 * self.m[i] + (1 - self.b1) * g
            self.s[i] = self.b2 * self.s[i] + (1 - self.b2) * g * g
            m_hat = self.m[i] / (1 - self.b1 ** self.t)
            s_hat = self.s[i] / (1 - self.b2 ** self.t)
            p.data -= self.lr * m_hat / (math.sqrt(s_hat) + self.eps)

    def zero_grad(self):
        for p in self.params:
            p.grad = 0.0


def bce_loss(model, X, y):
    """Loss function for a binary classifier with one output: bce_with_logits of the
    model's outputs. Provided, not a task: an example of what train() expects."""
    return bce_with_logits([model(x)[0] for x in X], y)


def train(model, X, y, loss_fn, optimizer, epochs=10, batch_size=32, rng=random,
          X_val=None, y_val=None, patience=None):
    """Task 8 (lesson 4). Train with shuffled mini-batches, and optional early stopping.

    loss_fn(model, X_batch, y_batch) returns a Value. Each epoch:
      1. order = list(range(len(X))); rng.shuffle(order)
      2. for each batch of up to batch_size consecutive indices in that order:
         optimizer.zero_grad(); loss = loss_fn(model, Xb, yb); loss.backward(); optimizer.step()
      3. record the mean of that epoch's batch losses (loss.data, weighted by batch size)
         in history["train"].
    If X_val is given, also compute loss_fn(model, X_val, y_val).data after each epoch and
    record it in history["val"]. Remember the parameter values (a list of floats) from the
    epoch with the lowest validation loss. If `patience` is set, stop early when the
    validation loss has not improved for `patience` epochs. At the end, restore the best
    parameter values and set history["best_epoch"] (counting from 1).
    Without validation data, history["val"] stays [] and history["best_epoch"] is the
    last epoch. Return history, a dict with keys "train", "val" and "best_epoch".
    """
    history = {"train": [], "val": [], "best_epoch": 0}
    params = model.parameters()
    best, best_vals, since = float("inf"), None, 0
    for epoch in range(1, epochs + 1):
        order = list(range(len(X)))
        rng.shuffle(order)
        total = 0.0
        for start in range(0, len(order), batch_size):
            idx = order[start:start + batch_size]
            optimizer.zero_grad()
            loss = loss_fn(model, [X[i] for i in idx], [y[i] for i in idx])
            loss.backward()
            optimizer.step()
            total += loss.data * len(idx)
        history["train"].append(total / len(X))
        history["best_epoch"] = epoch
        if X_val is not None:
            v = loss_fn(model, X_val, y_val).data
            history["val"].append(v)
            if v < best:
                best, best_vals, since = v, [p.data for p in params], 0
                best_epoch = epoch
            else:
                since += 1
                if patience is not None and since >= patience:
                    break
    if best_vals is not None:
        for p, val in zip(params, best_vals):
            p.data = val
        history["best_epoch"] = best_epoch
    return history


def grad_check(f, params, h=1e-5):
    """Task 9 (lesson 4). Compare autograd with numerical gradients.

    f() builds the loss from `params` and returns it as a Value. Reset every parameter's
    grad to 0, call f().backward() once to get the autograd gradients, then for each
    parameter estimate (f(p + h) - f(p - h)) / (2h) by nudging p.data (and restoring it).
    Return the largest absolute difference between the two, over all parameters.
    """
    for p in params:
        p.grad = 0.0
    f().backward()
    worst = 0.0
    for p in params:
        old = p.data
        p.data = old + h
        up = f().data
        p.data = old - h
        down = f().data
        p.data = old
        worst = max(worst, abs((up - down) / (2 * h) - p.grad))
    return worst
