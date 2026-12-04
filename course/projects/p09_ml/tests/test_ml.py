import math
import random
import unittest

import ml as M


class Close(unittest.TestCase):
    def assertVecAlmostEqual(self, got, want, places=6):
        got = list(got)
        self.assertEqual(len(got), len(want), "expected %d numbers, got %r" % (len(want), got))
        for g, w in zip(got, want):
            self.assertAlmostEqual(g, w, places=places, msg="got %r, expected %r" % (got, want))


def line_data(n=100, seed=1, noise=0.1):
    rng = random.Random(seed)
    X, y = [], []
    for _ in range(n):
        a, b = rng.uniform(-1, 1), rng.uniform(-1, 1)
        X.append([a, b])
        y.append(3.0 * a - 2.0 * b + 0.5 + rng.gauss(0, noise))
    return X, y


def blobs(n=200, seed=2):
    rng = random.Random(seed)
    X, y = [], []
    for i in range(n):
        lab = i % 2
        X.append([rng.gauss(1.5 if lab else -1.5, 1.0), rng.gauss(1.0 if lab else -1.0, 1.0)])
        y.append(lab)
    return X, y


class Task01_Split(Close):
    """Task 1 - train_test_split (lesson 1)"""

    def test_sizes_and_pairing(self):
        X = [[i, 10 * i] for i in range(20)]
        y = list(range(20))
        Xtr, Xte, ytr, yte = M.train_test_split(X, y, 0.25, random.Random(0))
        self.assertEqual((len(Xtr), len(Xte), len(ytr), len(yte)), (15, 5, 15, 5))
        for row, lab in zip(Xtr + Xte, ytr + yte):
            self.assertEqual(row, [lab, 10 * lab], "rows must stay with their labels")
        self.assertEqual(sorted(ytr + yte), y)
        self.assertNotEqual(ytr, y[:15], "the data should be shuffled")
        self.assertEqual(y, list(range(20)), "do not change the inputs")

    def test_uses_rng_shuffle(self):
        X, y = [[i] for i in range(10)], list(range(10))
        order = list(range(10))
        random.Random(4).shuffle(order)
        _, Xte, _, yte = M.train_test_split(X, y, 0.3, random.Random(4))
        self.assertEqual(yte, order[:3])

    def test_mismatch(self):
        with self.assertRaises(ValueError):
            M.train_test_split([[1], [2]], [1])


class Task02_Scaler(Close):
    """Task 2 - fit_scaler and apply_scaler (lesson 1)"""

    def test_fit(self):
        means, stds = M.fit_scaler([[1, 10], [3, 10]])
        self.assertVecAlmostEqual(means, [2.0, 10.0])
        self.assertVecAlmostEqual(stds, [1.0, 1.0])
        means, stds = M.fit_scaler([[2.0], [4.0], [4.0], [4.0], [5.0], [5.0], [7.0], [9.0]])
        self.assertVecAlmostEqual(means + stds, [5.0, 2.0])

    def test_apply(self):
        X = [[0.0, 100.0], [2.0, 300.0], [4.0, 500.0]]
        sc = M.fit_scaler(X)
        Z = M.apply_scaler(X, sc)
        for j in range(2):
            col = [r[j] for r in Z]
            self.assertAlmostEqual(sum(col) / 3, 0.0)
            self.assertAlmostEqual(math.sqrt(sum(v * v for v in col) / 3), 1.0)
        self.assertVecAlmostEqual(M.apply_scaler([[6.0, 700.0]], sc)[0], [Z[2][0] * 2, Z[2][1] * 2])
        self.assertEqual(X[0], [0.0, 100.0], "do not change the input")


class Task03_KNN(Close):
    """Task 3 - knn_predict (lesson 1)"""

    def test_simple(self):
        X = [[0, 0], [0, 1], [1, 0], [5, 5], [5, 6], [6, 5]]
        y = ["a", "a", "a", "b", "b", "b"]
        self.assertEqual(M.knn_predict(X, y, [0.2, 0.3], 3), "a")
        self.assertEqual(M.knn_predict(X, y, [5.5, 5.5], 3), "b")
        self.assertEqual(M.knn_predict(X, y, [4, 4], 1), "b")
        self.assertEqual(M.knn_predict(X, y, [0, 0], 100), "a", "k larger than the data uses all rows (tie -> nearest)")

    def test_ties(self):
        X, y = [[0.0], [1.0], [3.0], [10.0]], ["x", "y", "y", "x"]
        self.assertEqual(M.knn_predict(X, y, [0.4], 2), "x")
        self.assertEqual(M.knn_predict(X, y, [0.6], 2), "y")
        self.assertEqual(M.knn_predict(X, y, [0.6], 3), "y")

    def test_accuracy(self):
        X, y = blobs(300)
        Xtr, Xte, ytr, yte = X[:200], X[200:], y[:200], y[200:]
        acc = sum(M.knn_predict(Xtr, ytr, x, 7) == t for x, t in zip(Xte, yte)) / len(yte)
        self.assertGreater(acc, 0.85)


class Task04_Linear(Close):
    """Task 4 - predict_linear and fit_linear (lesson 2)"""

    def test_predict(self):
        self.assertVecAlmostEqual(M.predict_linear([[1, 2], [0, 0], [-1, 3]], [2.0, -1.0], 0.5), [0.5, 0.5, -4.5])

    def test_fit_recovers_weights(self):
        X, y = line_data(200)
        w, b = M.fit_linear(X, y, lr=0.2, epochs=600)
        self.assertVecAlmostEqual(w + [b], [3.0, -2.0, 0.5], places=1)

    def test_exact_update(self):
        w, b = M.fit_linear([[1.0], [2.0]], [2.0, 4.0], lr=0.1, epochs=1)
        self.assertVecAlmostEqual(w + [b], [1.0, 0.6])
        w, b = M.fit_linear([[1.0], [2.0]], [2.0, 4.0], lr=0.1, epochs=2)
        self.assertVecAlmostEqual(w + [b], [1.32, 0.78])

    def test_l2_shrinks(self):
        X, y = line_data(200)
        w0, _ = M.fit_linear(X, y, 0.2, 600)
        w1, _ = M.fit_linear(X, y, 0.2, 600, l2=0.5)
        self.assertLess(abs(w1[0]), abs(w0[0]) - 0.5)
        self.assertLess(abs(w1[1]), abs(w0[1]) - 0.3)


class Task05_Metrics(Close):
    """Task 5 - mse and r2_score (lesson 2)"""

    def test_values(self):
        self.assertAlmostEqual(M.mse([1, 2, 3], [1, 2, 5]), 4 / 3)
        self.assertAlmostEqual(M.r2_score([1, 2, 3], [1, 2, 3]), 1.0)
        self.assertAlmostEqual(M.r2_score([2, 2, 2], [1, 2, 3]), 0.0)
        self.assertAlmostEqual(M.r2_score([3, 2, 1], [1, 2, 3]), -3.0)

    def test_constant_labels(self):
        self.assertEqual(M.r2_score([4, 4], [4, 4]), 1.0)
        self.assertEqual(M.r2_score([4, 5], [4, 4]), 0.0)


class Task06_Logistic(Close):
    """Task 6 - predict_proba and fit_logistic (lesson 3)"""

    def test_predict_proba(self):
        p = M.predict_proba([[0, 0], [10, 0], [-10, 0]], [1.0, 0.0], 0.0)
        self.assertVecAlmostEqual(p, [0.5, 1 / (1 + math.exp(-10)), 1 / (1 + math.exp(10))])
        self.assertAlmostEqual(M.predict_proba([[1000.0]], [-1.0], 0.0)[0], 0.0)

    def test_exact_update(self):
        w, b = M.fit_logistic([[1.0], [-1.0]], [1, 0], lr=1.0, epochs=1)
        self.assertVecAlmostEqual(w + [b], [0.5, 0.0])

    def test_learns_blobs(self):
        X, y = blobs(400)
        w, b = M.fit_logistic(X, y, lr=0.5, epochs=300)
        self.assertGreater(w[0], 0.5)
        self.assertGreater(w[1], 0.2)
        acc = sum((p >= 0.5) == t for p, t in zip(M.predict_proba(X, w, b), y)) / len(y)
        self.assertGreater(acc, 0.9)
        w2, _ = M.fit_logistic(X, y, lr=0.5, epochs=300, l2=0.2)
        self.assertLess(abs(w2[0]), abs(w[0]))


class Task07_Confusion(Close):
    """Task 7 - confusion_matrix and precision_recall_f1 (lesson 3)"""

    def test_confusion(self):
        self.assertEqual(M.confusion_matrix([1, 1, 0, 0, 1], [1, 0, 1, 0, 1]), (2, 1, 1, 1))
        self.assertEqual(M.confusion_matrix([0, 0, 0], [0, 0, 0]), (0, 0, 0, 3))

    def test_prf(self):
        self.assertVecAlmostEqual(M.precision_recall_f1(24, 16, 6), (0.6, 0.8, 0.96 / 1.4))
        self.assertVecAlmostEqual(M.precision_recall_f1(0, 0, 5), (0.0, 0.0, 0.0))
        self.assertVecAlmostEqual(M.precision_recall_f1(3, 0, 0), (1.0, 1.0, 1.0))


class Task08_CrossValidation(Close):
    """Task 8 - kfold_indices and cross_validate (lesson 4)"""

    def test_kfold(self):
        self.assertEqual(M.kfold_indices(5, 2), [([1, 3], [0, 2, 4]), ([0, 2, 4], [1, 3])])
        folds = M.kfold_indices(10, 3)
        self.assertEqual(len(folds), 3)
        self.assertEqual(sorted(i for _, v in folds for i in v), list(range(10)))
        for tr, va in folds:
            self.assertEqual(sorted(tr + va), list(range(10)))
        with self.assertRaises(ValueError):
            M.kfold_indices(3, 5)
        with self.assertRaises(ValueError):
            M.kfold_indices(3, 1)

    def test_cross_validate(self):
        seen = []

        def fit(X, y):
            seen.append(len(X))
            return sum(y) / len(y)

        def score(model, X, y):
            return M.mse([model] * len(y), y)
        X = [[i] for i in range(6)]
        y = [0, 0, 0, 6, 6, 6]
        got = M.cross_validate(fit, score, X, y, k=3)
        self.assertEqual(seen, [4, 4, 4])
        self.assertAlmostEqual(got, 9.0)


class Task09_Polynomial(Close):
    """Task 9 - polynomial_features (lesson 4)"""

    def test_values(self):
        self.assertEqual(M.polynomial_features([[2.0], [3.0]], 3), [[2.0, 4.0, 8.0], [3.0, 9.0, 27.0]])
        self.assertEqual(M.polynomial_features([[-1.5]], 1), [[-1.5]])
        with self.assertRaises(ValueError):
            M.polynomial_features([[1.0]], 0)

    def test_fits_a_curve(self):
        rng = random.Random(3)
        X = [[rng.uniform(-1, 1)] for _ in range(80)]
        y = [1 - 2 * x[0] + 3 * x[0] ** 2 for x in X]
        P = M.polynomial_features(X, 2)
        w, b = M.fit_linear(P, y, lr=0.3, epochs=3000)
        self.assertVecAlmostEqual(w + [b], [-2.0, 3.0, 1.0], places=2)
