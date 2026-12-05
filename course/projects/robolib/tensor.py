"""A tiny matrix autograd library: the Project 10 engine, but each node holds a whole matrix.

Every Tensor is 2-D: a list of rows of floats. A row vector (such as a bias) is a 1 x n Tensor.
Operations record how they were made; loss.backward() fills in .grad for every Tensor that
needs it. It is slow next to PyTorch (plain Python, no GPU) but small enough to read in one
sitting, and fast enough to train the tiny GPT in Project 12 in about a minute.

    a = Tensor.randn(3, 4, rng)        b = Tensor([[1.0], [2.0], [3.0], [4.0]])
    c = (a @ b).relu()                 loss = cross_entropy(logits, targets)
    loss.backward()                    opt = Adam(params, lr=0.01); opt.step(); opt.zero_grad()

Operations: @ (matmul), + (same shape, or a 1 x n row added to every row), * scalar, .T,
.relu(), softmax(x, causal), layer_norm(x, gamma, beta), embedding(table, ids),
concat_cols([...]), x.cols(a, b), cross_entropy(logits, targets).
"""
import math
import random


def _zeros(r, c):
    return [[0.0] * c for _ in range(r)]


class Tensor:
    __slots__ = ("data", "grad", "_prev", "_backward", "requires_grad", "name")

    def __init__(self, data, _prev=(), requires_grad=False, name=""):
        self.data = [list(map(float, row)) for row in data] if not _prev else data
        self.grad = None
        self._prev = _prev
        self._backward = None
        self.requires_grad = requires_grad or any(p.requires_grad for p in _prev)
        self.name = name

    # ---- construction helpers
    @staticmethod
    def zeros(r, c, requires_grad=False):
        return Tensor(_zeros(r, c), requires_grad=requires_grad)

    @staticmethod
    def randn(r, c, rng=None, scale=None, requires_grad=True):
        rng = rng or random.Random(0)
        s = scale if scale is not None else 1.0 / math.sqrt(r)
        return Tensor([[rng.gauss(0, s) for _ in range(c)] for _ in range(r)], requires_grad=requires_grad)

    @property
    def shape(self):
        return (len(self.data), len(self.data[0]) if self.data else 0)

    def item(self):
        return self.data[0][0]

    def __repr__(self):
        r, c = self.shape
        if r * c <= 12:
            return "Tensor(%s)" % [[round(v, 4) for v in row] for row in self.data]
        return "Tensor(shape=%dx%d)" % (r, c)

    def _acc(self, g):
        """Add gradient g (same shape) into self.grad."""
        if not self.requires_grad:
            return
        if self.grad is None:
            self.grad = [row[:] for row in g]
        else:
            for gr, row in zip(self.grad, g):
                for j, v in enumerate(row):
                    gr[j] += v

    # ---- operations
    def __matmul__(self, other):
        A, B = self.data, other.data
        Bt = list(zip(*B))
        out = Tensor([[sum(a * b for a, b in zip(row, col)) for col in Bt] for row in A], (self, other))

        def back():
            G = out.grad
            if self.requires_grad:                      # dA = G @ B^T
                self._acc([[sum(g * b for g, b in zip(grow, brow)) for brow in B] for grow in G])
            if other.requires_grad:                     # dB = A^T @ G
                At, Gt = list(zip(*A)), list(zip(*G))
                other._acc([[sum(a * g for a, g in zip(acol, gcol)) for gcol in Gt] for acol in At])
        out._backward = back
        return out

    def __add__(self, other):
        A, B = self.data, other.data
        if len(B) == 1 and len(A) > 1:                  # broadcast a row over every row
            b0 = B[0]
            out = Tensor([[a + b for a, b in zip(row, b0)] for row in A], (self, other))

            def back():
                self._acc(out.grad)
                other._acc([[sum(col) for col in zip(*out.grad)]])
        else:
            out = Tensor([[a + b for a, b in zip(ra, rb)] for ra, rb in zip(A, B)], (self, other))

            def back():
                self._acc(out.grad)
                other._acc(out.grad)
        out._backward = back
        return out

    def __mul__(self, s):
        s = float(s)
        out = Tensor([[a * s for a in row] for row in self.data], (self,))
        out._backward = lambda: self._acc([[g * s for g in row] for row in out.grad])
        return out

    __rmul__ = __mul__

    @property
    def T(self):
        out = Tensor([list(c) for c in zip(*self.data)], (self,))
        out._backward = lambda: self._acc([list(c) for c in zip(*out.grad)])
        return out

    def relu(self):
        out = Tensor([[a if a > 0 else 0.0 for a in row] for row in self.data], (self,))
        out._backward = lambda: self._acc([[g if a > 0 else 0.0 for g, a in zip(gr, ar)]
                                           for gr, ar in zip(out.grad, self.data)])
        return out

    def cols(self, a, b):
        """Columns a..b-1 (used to split attention heads)."""
        out = Tensor([row[a:b] for row in self.data], (self,))

        def back():
            c = self.shape[1]
            self._acc([[0.0] * a + list(g) + [0.0] * (c - b) for g in out.grad])
        out._backward = back
        return out

    # ---- backward pass
    def backward(self):
        order, seen = [], set()
        stack = [(self, False)]
        while stack:                                    # iterative topological sort
            node, done = stack.pop()
            if done:
                order.append(node)
                continue
            if id(node) in seen:
                continue
            seen.add(id(node))
            stack.append((node, True))
            for p in node._prev:
                if id(p) not in seen:
                    stack.append((p, False))
        self.grad = [[1.0] * self.shape[1] for _ in range(self.shape[0])]
        for node in reversed(order):
            if node._backward is not None and node.grad is not None:
                node._backward()


def softmax(x, causal=False):
    """Softmax along each row. With causal=True, row i only uses columns 0..i (the rest get 0)."""
    rows = []
    for i, row in enumerate(x.data):
        n = i + 1 if causal else len(row)
        m = max(row[:n])
        e = [math.exp(v - m) for v in row[:n]]
        s = sum(e)
        rows.append([v / s for v in e] + [0.0] * (len(row) - n))
    out = Tensor(rows, (x,))

    def back():
        g = []
        for y, dy in zip(out.data, out.grad):
            dot = sum(a * b for a, b in zip(y, dy))
            g.append([a * (b - dot) for a, b in zip(y, dy)])
        x._acc(g)
    out._backward = back
    return out


def layer_norm(x, gamma, beta, eps=1e-5):
    """Normalise each row to mean 0 and variance 1, then scale by gamma and shift by beta (1 x n)."""
    n = x.shape[1]
    xhat, inv = [], []
    for row in x.data:
        mu = sum(row) / n
        var = sum((v - mu) ** 2 for v in row) / n
        iv = 1.0 / math.sqrt(var + eps)
        inv.append(iv)
        xhat.append([(v - mu) * iv for v in row])
    g0, b0 = gamma.data[0], beta.data[0]
    out = Tensor([[h * g + b for h, g, b in zip(row, g0, b0)] for row in xhat], (x, gamma, beta))

    def back():
        G = out.grad
        gamma._acc([[sum(G[i][j] * xhat[i][j] for i in range(len(G))) for j in range(n)]])
        beta._acc([[sum(G[i][j] for i in range(len(G))) for j in range(n)]])
        if x.requires_grad:
            dx = []
            for gr, hr, iv in zip(G, xhat, inv):
                dh = [g * gg for g, gg in zip(gr, g0)]
                m1 = sum(dh) / n
                m2 = sum(a * b for a, b in zip(dh, hr)) / n
                dx.append([iv * (d - m1 - h * m2) for d, h in zip(dh, hr)])
            x._acc(dx)
    out._backward = back
    return out


def embedding(table, ids):
    """Rows of `table` picked by the list of integer ids (one row per id)."""
    out = Tensor([table.data[i][:] for i in ids], (table,))

    def back():
        if not table.requires_grad:
            return
        if table.grad is None:
            table.grad = _zeros(*table.shape)
        for i, g in zip(ids, out.grad):
            row = table.grad[i]
            for j, v in enumerate(g):
                row[j] += v
    out._backward = back
    return out


def concat_cols(parts):
    """Join tensors with the same number of rows side by side."""
    out = Tensor([sum((p.data[i] for p in parts), []) for i in range(parts[0].shape[0])], tuple(parts))

    def back():
        c = 0
        for p in parts:
            w = p.shape[1]
            p._acc([row[c:c + w] for row in out.grad])
            c += w
    out._backward = back
    return out


def cross_entropy(logits, targets):
    """Mean of -log softmax(logits[i])[targets[i]] over the rows. Returns a 1 x 1 Tensor."""
    probs, total = [], 0.0
    for row, t in zip(logits.data, targets):
        m = max(row)
        e = [math.exp(v - m) for v in row]
        s = sum(e)
        p = [v / s for v in e]
        probs.append(p)
        total -= math.log(max(p[t], 1e-12))
    n = len(targets)
    out = Tensor([[total / n]], (logits,))

    def back():
        g = out.grad[0][0] / n
        logits._acc([[(pv - (1.0 if j == t else 0.0)) * g for j, pv in enumerate(p)]
                     for p, t in zip(probs, targets)])
    out._backward = back
    return out


class Adam:
    """The Adam optimizer (as in Project 10) for a list of Tensors."""

    def __init__(self, params, lr=0.01, beta1=0.9, beta2=0.999, eps=1e-8):
        self.params, self.lr, self.b1, self.b2, self.eps = list(params), lr, beta1, beta2, eps
        self.m = [_zeros(*p.shape) for p in self.params]
        self.v = [_zeros(*p.shape) for p in self.params]
        self.t = 0

    def step(self):
        self.t += 1
        c1, c2 = 1 - self.b1 ** self.t, 1 - self.b2 ** self.t
        for p, M, V in zip(self.params, self.m, self.v):
            if p.grad is None:
                continue
            for row, grow, mrow, vrow in zip(p.data, p.grad, M, V):
                for j, g in enumerate(grow):
                    mrow[j] = self.b1 * mrow[j] + (1 - self.b1) * g
                    vrow[j] = self.b2 * vrow[j] + (1 - self.b2) * g * g
                    row[j] -= self.lr * (mrow[j] / c1) / (math.sqrt(vrow[j] / c2) + self.eps)

    def zero_grad(self):
        for p in self.params:
            p.grad = None
