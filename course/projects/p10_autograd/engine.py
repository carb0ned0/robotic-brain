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
        raise NotImplementedError("Task 1: Value.__add__")

    def __mul__(self, other):
        """Task 1 (lesson 2), part 2. Return a new Value for self * other.

        Its _backward adds other.data * out.grad to self.grad and self.data * out.grad to
        other.grad. __radd__ and __rmul__ (below) make 2 + v and 2 * v work too.
        """
        raise NotImplementedError("Task 1: Value.__mul__")

    def __radd__(self, other):
        return self + other

    def __rmul__(self, other):
        return self * other

    def __pow__(self, k):
        """Task 2 (lesson 2), part 1. self ** k for a plain number k (int or float).
        Local derivative: k * self.data ** (k - 1). Raise TypeError if k is a Value.
        """
        raise NotImplementedError("Task 2: Value.__pow__")

    def __neg__(self):
        """Task 2 (lesson 2), part 2. -self, built from multiplication by -1."""
        raise NotImplementedError("Task 2: Value.__neg__")

    def __sub__(self, other):
        """Task 2 (lesson 2), part 3. self - other, built from addition and negation."""
        raise NotImplementedError("Task 2: Value.__sub__")

    def __rsub__(self, other):
        """Task 2 (lesson 2), part 4. other - self, where other is a plain number."""
        raise NotImplementedError("Task 2: Value.__rsub__")

    def __truediv__(self, other):
        """Task 2 (lesson 2), part 5. self / other, built as self * other ** -1."""
        raise NotImplementedError("Task 2: Value.__truediv__")

    def __rtruediv__(self, other):
        """Task 2 (lesson 2), part 6. other / self, where other is a plain number."""
        raise NotImplementedError("Task 2: Value.__rtruediv__")

    # ---------------------------------------------------------------- lesson 3: functions

    def relu(self):
        """Task 3 (lesson 3), part 1. max(0, self). Local derivative: 1 if self.data > 0, else 0."""
        raise NotImplementedError("Task 3: Value.relu")

    def tanh(self):
        """Task 3 (lesson 3), part 2. tanh(self). Local derivative: 1 - tanh^2."""
        raise NotImplementedError("Task 3: Value.tanh")

    def exp(self):
        """Task 3 (lesson 3), part 3. e ** self. Local derivative: e ** self (the output itself)."""
        raise NotImplementedError("Task 3: Value.exp")

    def log(self):
        """Task 3 (lesson 3), part 4. Natural log of self (self.data must be > 0, else raise
        ValueError). Local derivative: 1 / self.data."""
        raise NotImplementedError("Task 3: Value.log")

    def backward(self):
        """Task 4 (lesson 3). Backpropagate from this Value.

        Build a list of every Value this one depends on (including itself) in topological
        order, each node after all of its _prev inputs, with each node listed once. Set
        self.grad = 1.0, then call _backward() on every node in REVERSE order.
        Tip: deep graphs can exceed Python's recursion limit, so an explicit stack is safer
        than a recursive helper (the tests include a chain of 5,000 additions).
        """
        raise NotImplementedError("Task 4: Value.backward")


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
        raise NotImplementedError("Task 5: Neuron.__init__")

    def __call__(self, x):
        raise NotImplementedError("Task 5: Neuron.__call__")

    def parameters(self):
        raise NotImplementedError("Task 5: Neuron.parameters")


class Layer:
    """Task 5 (lesson 3), part 2. n_out neurons that all read the same n_in inputs.

    __init__(n_in, n_out, act="tanh", rng=random): create the neurons in order.
    __call__(x): a list of the n_out neuron outputs.
    parameters(): every neuron's parameters, neuron by neuron.
    """

    def __init__(self, n_in, n_out, act="tanh", rng=random):
        raise NotImplementedError("Task 5: Layer.__init__")

    def __call__(self, x):
        raise NotImplementedError("Task 5: Layer.__call__")

    def parameters(self):
        raise NotImplementedError("Task 5: Layer.parameters")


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
        raise NotImplementedError("Task 5: MLP.__init__")

    def __call__(self, x):
        raise NotImplementedError("Task 5: MLP.__call__")

    def parameters(self):
        raise NotImplementedError("Task 5: MLP.parameters")

    def zero_grad(self):
        raise NotImplementedError("Task 5: MLP.zero_grad")


# ---------------------------------------------------------------- lesson 4: training well

def mse_loss(preds, targets):
    """Task 6 (lesson 4), part 1. Mean of (pred - target)^2 as a Value. preds are Values,
    targets plain numbers."""
    raise NotImplementedError("Task 6: mse_loss")


def bce_with_logits(logits, targets):
    """Task 6 (lesson 4), part 2. Mean binary cross-entropy of sigmoid(logit) against 0/1
    targets, as a Value, computed stably without ever taking log(0):

        for z >= 0:  loss = z - z*y + log(1 + exp(-z))
        for z <  0:  loss = -z*y + log(1 + exp(z))

    (choose the branch with z.data; both are exact rewrites of the cross-entropy).
    """
    raise NotImplementedError("Task 6: bce_with_logits")


class SGD:
    """Task 7 (lesson 4), part 1. Stochastic gradient descent with optional momentum.

    __init__(params, lr=0.01, momentum=0.0): keep one velocity per parameter, starting at 0.
    step(): for each parameter, v = momentum * v + grad, then data -= lr * v.
        (With momentum 0 this is plain data -= lr * grad.)
    zero_grad(): set every parameter's grad to 0.0.
    """

    def __init__(self, params, lr=0.01, momentum=0.0):
        raise NotImplementedError("Task 7: SGD.__init__")

    def step(self):
        raise NotImplementedError("Task 7: SGD.step")

    def zero_grad(self):
        raise NotImplementedError("Task 7: SGD.zero_grad")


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
        raise NotImplementedError("Task 7: Adam.__init__")

    def step(self):
        raise NotImplementedError("Task 7: Adam.step")

    def zero_grad(self):
        raise NotImplementedError("Task 7: Adam.zero_grad")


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
    raise NotImplementedError("Task 8: train")


def grad_check(f, params, h=1e-5):
    """Task 9 (lesson 4). Compare autograd with numerical gradients.

    f() builds the loss from `params` and returns it as a Value. Reset every parameter's
    grad to 0, call f().backward() once to get the autograd gradients, then for each
    parameter estimate (f(p + h) - f(p - h)) / (2h) by nudging p.data (and restoring it).
    Return the largest absolute difference between the two, over all parameters.
    """
    raise NotImplementedError("Task 9: grad_check")
