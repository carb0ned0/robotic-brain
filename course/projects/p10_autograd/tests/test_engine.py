import math
import random
import unittest

import engine as E
from engine import Value


def num_grad(fn, xs, h=1e-6):
    out = []
    for i in range(len(xs)):
        up = list(xs); up[i] += h
        dn = list(xs); dn[i] -= h
        out.append((fn(*up) - fn(*dn)) / (2 * h))
    return out


class Task01_AddMul(unittest.TestCase):
    """Task 1 - Value addition and multiplication (lesson 2)"""

    def test_forward(self):
        a, b = Value(2.0), Value(-3.0)
        self.assertEqual((a + b).data, -1.0)
        self.assertEqual((a * b).data, -6.0)
        self.assertEqual((a + 5).data, 7.0)
        self.assertEqual((4 * a).data, 8.0)
        self.assertEqual((1.5 + a).data, 3.5)
        c = a * b
        self.assertEqual(set(map(id, c._prev)), {id(a), id(b)})

    def test_local_backward(self):
        a, b = Value(2.0), Value(-3.0)
        c = a * b
        c.grad = 2.0
        c._backward()
        self.assertEqual((a.grad, b.grad), (-6.0, 4.0))
        d = a + b
        d.grad = 1.5
        d._backward()
        self.assertEqual((a.grad, b.grad), (-4.5, 5.5), "backward rules must ADD to grad")


class Task02_MoreArithmetic(unittest.TestCase):
    """Task 2 - subtraction, division, powers and negation (lesson 2)"""

    def test_forward(self):
        a, b = Value(6.0), Value(1.5)
        self.assertEqual((a - b).data, 4.5)
        self.assertEqual((a / b).data, 4.0)
        self.assertEqual((a ** 2).data, 36.0)
        self.assertEqual((-a).data, -6.0)
        self.assertEqual((10 - a).data, 4.0)
        self.assertEqual((3 / b).data, 2.0)
        self.assertEqual((a - 1).data, 5.0)
        self.assertAlmostEqual((b ** 0.5).data, math.sqrt(1.5))
        with self.assertRaises(TypeError):
            a ** b

    def test_pow_backward(self):
        a = Value(3.0)
        p = a ** 3
        p.grad = 1.0
        p._backward()
        self.assertAlmostEqual(a.grad, 27.0)


class Task03_Functions(unittest.TestCase):
    """Task 3 - relu, tanh, exp and log (lesson 3)"""

    def test_forward(self):
        self.assertEqual(Value(-2.0).relu().data, 0.0)
        self.assertEqual(Value(1.5).relu().data, 1.5)
        self.assertAlmostEqual(Value(0.5).tanh().data, math.tanh(0.5))
        self.assertAlmostEqual(Value(1.2).exp().data, math.exp(1.2))
        self.assertAlmostEqual(Value(2.0).log().data, math.log(2.0))
        with self.assertRaises(ValueError):
            Value(0.0).log()

    def test_local_backward(self):
        for fn, x, d in [(lambda v: v.relu(), 2.0, 1.0), (lambda v: v.relu(), -1.0, 0.0),
                         (lambda v: v.tanh(), 0.5, 1 - math.tanh(0.5) ** 2),
                         (lambda v: v.exp(), 1.2, math.exp(1.2)), (lambda v: v.log(), 2.0, 0.5)]:
            a = Value(x)
            out = fn(a)
            out.grad = 2.0
            out._backward()
            self.assertAlmostEqual(a.grad, 2.0 * d, places=6)


class Task04_Backward(unittest.TestCase):
    """Task 4 - backward with a topological sort (lesson 3)"""

    def test_neuron(self):
        x, y, w, b = Value(1.5), Value(0.5), Value(0.8), Value(-0.3)
        L = ((w * x + b).tanh() - y) ** 2
        L.backward()
        self.assertAlmostEqual(L.grad, 1.0)
        self.assertAlmostEqual(w.grad, 0.31596, places=4)
        self.assertAlmostEqual(b.grad, 0.21064, places=4)

    def test_shared_values(self):
        a = Value(3.0)
        f = a * a + a
        f.backward()
        self.assertAlmostEqual(a.grad, 7.0)
        a, b = Value(-1.3), Value(0.7)
        c = a * b
        g = (c + c.exp()) * c / (b ** 2 + 1) - c.tanh()

        def ref(a, b):
            c = a * b
            return (c + math.exp(c)) * c / (b * b + 1) - math.tanh(c)
        g.backward()
        na, nb = num_grad(ref, [-1.3, 0.7])
        self.assertAlmostEqual(a.grad, na, places=5)
        self.assertAlmostEqual(b.grad, nb, places=5)

    def test_deep_chain(self):
        a = Value(1.0)
        s = a
        for _ in range(5000):
            s = s + a
        s.backward()
        self.assertAlmostEqual(a.grad, 5001.0)


class Task05_Network(unittest.TestCase):
    """Task 5 - Neuron, Layer and MLP (lesson 3)"""

    def test_shapes_and_params(self):
        m = E.MLP(3, [4, 4, 1], rng=random.Random(0))
        self.assertEqual(len(m.parameters()), 4 * 4 + 4 * 5 + 1 * 5)
        out = m([1.0, -2.0, 0.5])
        self.assertEqual(len(out), 1)
        self.assertIsInstance(out[0], Value)
        self.assertEqual([n.act for n in m.layers[-1].neurons], ["linear"])
        self.assertEqual([n.act for n in m.layers[0].neurons], ["tanh"] * 4)

    def test_neuron(self):
        n = E.Neuron(2, "relu", rng=random.Random(1))
        self.assertEqual(len(n.parameters()), 3)
        n.w[0].data, n.w[1].data, n.b.data = 2.0, -1.0, 0.5
        self.assertAlmostEqual(n([1.0, 1.0]).data, 1.5)
        self.assertAlmostEqual(n([0.0, 3.0]).data, 0.0)
        rng = random.Random(5)
        expected = [rng.gauss(0, 1 / math.sqrt(4)) for _ in range(4)]
        n2 = E.Neuron(4, rng=random.Random(5))
        self.assertEqual([round(w.data, 9) for w in n2.w], [round(v, 9) for v in expected])
        with self.assertRaises(ValueError):
            E.Neuron(2, "swish")

    def test_zero_grad_and_learning(self):
        rng = random.Random(2)
        m = E.MLP(1, [8, 1], rng=rng)
        xs = [i / 10 for i in range(-10, 11)]
        for _ in range(200):
            m.zero_grad()
            loss = E.Value(0.0)
            for x in xs:
                loss = loss + (m([x])[0] - x * x) ** 2
            loss = loss * (1 / len(xs))
            loss.backward()
            for p in m.parameters():
                p.data -= 0.2 * p.grad
        self.assertLess(loss.data, 0.01)
        m.zero_grad()
        self.assertTrue(all(p.grad == 0.0 for p in m.parameters()))


class Task06_Losses(unittest.TestCase):
    """Task 6 - mse_loss and bce_with_logits (lesson 4)"""

    def test_mse(self):
        preds = [Value(1.0), Value(2.0), Value(4.0)]
        loss = E.mse_loss(preds, [1.0, 2.0, 2.0])
        self.assertAlmostEqual(loss.data, 4 / 3)
        loss.backward()
        self.assertAlmostEqual(preds[2].grad, 4 / 3)

    def test_bce(self):
        zs = [Value(0.0), Value(2.0), Value(-3.0)]
        ys = [1, 0, 0]

        def ref(z, y):
            p = 1 / (1 + math.exp(-z))
            return -(y * math.log(p) + (1 - y) * math.log(1 - p))
        loss = E.bce_with_logits(zs, ys)
        self.assertAlmostEqual(loss.data, sum(ref(z.data, y) for z, y in zip(zs, ys)) / 3)
        loss.backward()
        for z, y in zip(zs, ys):
            self.assertAlmostEqual(z.grad, (1 / (1 + math.exp(-z.data)) - y) / 3, places=6)

    def test_bce_extreme(self):
        loss = E.bce_with_logits([Value(800.0), Value(-800.0)], [0, 1])
        self.assertAlmostEqual(loss.data, 800.0)


class Task07_Optimizers(unittest.TestCase):
    """Task 7 - SGD with momentum, and Adam (lesson 4)"""

    def test_sgd(self):
        p = Value(1.0)
        opt = E.SGD([p], lr=0.1, momentum=0.9)
        p.grad = 2.0
        opt.step()
        self.assertAlmostEqual(p.data, 0.8)
        opt.step()
        self.assertAlmostEqual(p.data, 0.8 - 0.1 * 3.8)
        opt.zero_grad()
        self.assertEqual(p.grad, 0.0)
        q = Value(1.0)
        plain = E.SGD([q], lr=0.5)
        q.grad = 1.0
        plain.step()
        self.assertAlmostEqual(q.data, 0.5)

    def test_adam(self):
        p = Value(1.0)
        opt = E.Adam([p], lr=0.1)
        p.grad = 4.0
        opt.step()
        self.assertAlmostEqual(p.data, 0.9, places=6, msg="the first Adam step has size lr")
        p.grad = -1.0
        opt.step()
        m = 0.9 * 0.4 + 0.1 * -1.0
        s = 0.999 * 0.016 + 0.001 * 1.0
        expected = 0.9 - 0.1 * (m / (1 - 0.81)) / (math.sqrt(s / (1 - 0.999 ** 2)) + 1e-8)
        self.assertAlmostEqual(p.data, expected, places=6)

    def test_valley(self):
        x, y = Value(1.0), Value(10.0)
        opt = E.Adam([x, y], lr=0.3)
        for _ in range(300):
            opt.zero_grad()
            loss = 50 * x ** 2 + 0.5 * y ** 2
            loss.backward()
            opt.step()
        self.assertLess(loss.data, 1e-2)


class Task08_Train(unittest.TestCase):
    """Task 8 - train with mini-batches and early stopping (lesson 4)"""

    @staticmethod
    def xor_data():
        X, y = [], []
        rng = random.Random(3)
        for _ in range(80):
            a, b = rng.choice((0, 1)), rng.choice((0, 1))
            X.append([a + rng.gauss(0, 0.1), b + rng.gauss(0, 0.1)])
            y.append(a ^ b)
        return X, y

    def test_learns_xor(self):
        X, y = self.xor_data()
        model = E.MLP(2, [6, 1], rng=random.Random(4))
        opt = E.Adam(model.parameters(), lr=0.05)
        hist = E.train(model, X, y, E.bce_loss, opt, epochs=40, batch_size=16, rng=random.Random(5))
        self.assertEqual(len(hist["train"]), 40)
        self.assertEqual(hist["val"], [])
        self.assertEqual(hist["best_epoch"], 40)
        self.assertLess(hist["train"][-1], hist["train"][0] / 3)
        acc = sum((model(x)[0].data > 0) == bool(t) for x, t in zip(X, y)) / len(y)
        self.assertGreater(acc, 0.95)

    def test_batches(self):
        calls = []

        def loss_fn(model, Xb, yb):
            calls.append(len(Xb))
            return model([1.0])[0] * 0.0
        model = E.MLP(1, [1], rng=random.Random(0))
        E.train(model, [[0.0]] * 10, [0] * 10, loss_fn, E.SGD(model.parameters()), epochs=2, batch_size=4)
        self.assertEqual(calls, [4, 4, 2, 4, 4, 2])

    def test_early_stopping_restores_best(self):
        vals = iter([3.0, 2.0, 1.0, 1.5, 1.7, 1.8, 0.5])
        model = E.MLP(1, [1], rng=random.Random(0))
        seen = []

        def loss_fn(m, Xb, yb):
            if len(Xb) == 1:                                   # the validation call
                seen.append(m.parameters()[0].data)
                return Value(next(vals))
            return (m([1.0])[0] - 5.0) ** 2
        hist = E.train(model, [[1.0]] * 4, [0] * 4, loss_fn, E.SGD(model.parameters(), lr=0.01),
                       epochs=7, batch_size=4, X_val=[[1.0]], y_val=[0], patience=3)
        self.assertEqual(hist["val"], [3.0, 2.0, 1.0, 1.5, 1.7, 1.8], "should stop 3 epochs after the best")
        self.assertEqual(hist["best_epoch"], 3)
        self.assertEqual(len(hist["train"]), 6)
        self.assertAlmostEqual(model.parameters()[0].data, seen[2], msg="restore the best epoch's weights")


class Task09_GradCheck(unittest.TestCase):
    """Task 9 - grad_check (lesson 4)"""

    def test_correct_engine(self):
        m = E.MLP(3, [4, 1], rng=random.Random(7))
        X, y = [[0.5, -1.0, 2.0], [1.0, 0.0, -0.5]], [1, 0]
        worst = E.grad_check(lambda: E.bce_loss(m, X, y), m.parameters())
        self.assertLess(worst, 1e-6)

    def test_finds_a_bug(self):
        a = Value(2.0)

        def f():
            out = Value(a.data ** 2, (a,))

            def bad():
                a.grad += 3 * a.data * out.grad                # wrong: should be 2 * a
            out._backward = bad
            return out
        self.assertAlmostEqual(E.grad_check(f, [a]), 2.0, places=4)
        self.assertEqual(a.data, 2.0, "restore each parameter after nudging it")
