"""Tests for Project 12. Run them with:  python3 check.py p12"""
import math
import random
import unittest

import tiny_gpt as G
from robolib.tensor import Tensor, softmax, layer_norm, embedding, concat_cols, cross_entropy
from robolib.textlib import robot_commands, split_lines


def small_corpus():
    train, val = split_lines(robot_commands(300, seed=3))
    return train, val


class Task01_Pairs(unittest.TestCase):
    """Task 1 - get_pair_counts and merge (lesson 1)"""

    def test_pair_counts(self):
        self.assertEqual(G.get_pair_counts([1, 2, 1, 2, 3]), {(1, 2): 2, (2, 1): 1, (2, 3): 1})
        self.assertEqual(G.get_pair_counts([4]), {})
        self.assertEqual(G.get_pair_counts([]), {})

    def test_merge(self):
        self.assertEqual(G.merge([1, 2, 3, 1, 2], (1, 2), 9), [9, 3, 9])
        self.assertEqual(G.merge([5, 5, 5], (5, 5), 7), [7, 5])
        self.assertEqual(G.merge([5, 5, 5, 5], (5, 5), 7), [7, 7])
        self.assertEqual(G.merge([1, 3, 2], (1, 2), 9), [1, 3, 2])

    def test_merge_does_not_change_input(self):
        ids = [1, 2, 1, 2]
        G.merge(ids, (1, 2), 9)
        self.assertEqual(ids, [1, 2, 1, 2])


class Task02_TrainBPE(unittest.TestCase):
    """Task 2 - BPETokenizer.train (lesson 1)"""

    def test_docstring_example(self):
        t = G.BPETokenizer()
        ids = t.train("aaab", 10)
        self.assertEqual(t.vocab, {0: "a", 1: "b", 2: "aa"})
        self.assertEqual(ids, [2, 0, 1])
        self.assertEqual(t.merges, {(0, 0): 2})

    def test_vocab_size_and_order(self):
        train, _ = small_corpus()
        t = G.BPETokenizer()
        ids = t.train(train, 50)
        self.assertEqual(len(t.vocab), 50)
        n_chars = len(set(train))
        self.assertEqual([t.vocab[i] for i in range(n_chars)], sorted(set(train)))
        self.assertEqual("".join(t.vocab[i] for i in ids), train)
        self.assertLess(len(ids), len(train) * 0.6, "50 tokens should compress this text a lot")

    def test_first_merge_is_most_frequent_pair(self):
        t = G.BPETokenizer()
        t.train("xyxyxyzz", 6)
        first = min(t.merges, key=t.merges.get)
        self.assertEqual(t.vocab[t.merges[first]], "xy")

    def test_ties_choose_the_smallest_pair(self):
        t = G.BPETokenizer()
        t.train("abab cdcd", 6)        # (a,b) and (c,d) both occur twice; (a,b) is smaller
        first = min(t.merges, key=t.merges.get)
        self.assertEqual(t.vocab[t.merges[first]], "ab")

    def test_never_merges_across_newlines(self):
        train, _ = small_corpus()
        t = G.BPETokenizer()
        t.train(train, 70)
        for i, s in t.vocab.items():
            if len(s) > 1:
                self.assertNotIn("\n", s, "token %r crosses a line break" % s)


class Task03_EncodeDecode(unittest.TestCase):
    """Task 3 - BPETokenizer.encode and decode (lesson 1)"""

    def test_docstring_example(self):
        t = G.BPETokenizer()
        t.train("aaab", 10)
        self.assertEqual(t.encode("aaaa"), [2, 2])
        self.assertEqual(t.encode("ba"), [1, 0])
        self.assertEqual(t.decode([2, 2, 1]), "aaaab")

    def test_round_trip_and_matches_training(self):
        train, val = small_corpus()
        t = G.BPETokenizer()
        ids = t.train(train, 60)
        self.assertEqual(t.encode(train), ids)
        for line in val.split("\n")[:20]:
            self.assertEqual(t.decode(t.encode(line + "\n")), line + "\n")

    def test_earliest_merge_wins(self):
        t = G.BPETokenizer()
        t.vocab = {0: "a", 1: "b", 2: "c", 3: "bc", 4: "ab"}
        t.stoi = {"a": 0, "b": 1, "c": 2}
        t.merges = {(1, 2): 3, (0, 1): 4}            # "bc" was learned before "ab"
        self.assertEqual(t.encode("abc"), [0, 3])
        self.assertEqual(t.encode("ab"), [4])
        self.assertEqual(t.decode([0, 3]), "abc")

    def test_single_character(self):
        t = G.BPETokenizer()
        t.train("hello hello", 12)
        self.assertEqual(t.encode("h"), [t.stoi["h"]])
        self.assertEqual(t.encode(""), [])


class Task04_Bigram(unittest.TestCase):
    """Task 4 - BigramLM.fit and loss (lesson 2)"""

    def test_probabilities(self):
        m = G.BigramLM().fit([0, 1, 0, 1], 2, alpha=0)
        self.assertAlmostEqual(m.logp[0][1], 0.0, places=9)
        self.assertLess(m.logp[0][0], -100)
        m = G.BigramLM().fit([0, 1, 0, 0], 2, alpha=1.0)
        # from 0: one 0->1, one 0->0, plus alpha=1 each: (1+1)/(2+2) = 0.5 each
        self.assertAlmostEqual(math.exp(m.logp[0][0]), 0.5, places=9)
        self.assertAlmostEqual(math.exp(m.logp[1][0]), 2 / 3, places=9)

    def test_rows_sum_to_one(self):
        rng = random.Random(0)
        ids = [rng.randrange(5) for _ in range(200)]
        m = G.BigramLM().fit(ids, 5, alpha=0.1)
        for row in m.logp:
            self.assertAlmostEqual(sum(math.exp(v) for v in row), 1.0, places=9)

    def test_loss(self):
        m = G.BigramLM().fit([0, 1, 0, 0], 2, alpha=1.0)
        expect = -(m.logp[0][1] + m.logp[1][0]) / 2
        self.assertAlmostEqual(m.loss([0, 1, 0]), expect, places=9)
        uniform = G.BigramLM().fit([], 4, alpha=1.0)
        self.assertAlmostEqual(uniform.loss([0, 1, 2, 3]), math.log(4), places=9)


class Task05_Sample(unittest.TestCase):
    """Task 5 - sample_next (lesson 2)"""

    def test_greedy(self):
        self.assertEqual(G.sample_next([0.0, 5.0, 1.0], 0), 1)
        self.assertEqual(G.sample_next([2.0, 2.0, 1.0], 0), 0)

    def test_matches_probabilities(self):
        rng = random.Random(4)
        logits = [math.log(0.6), math.log(0.3), math.log(0.1)]
        counts = [0, 0, 0]
        for _ in range(6000):
            counts[G.sample_next(logits, 1.0, None, rng)] += 1
        for c, p in zip(counts, (0.6, 0.3, 0.1)):
            self.assertAlmostEqual(c / 6000, p, delta=0.025)

    def test_temperature(self):
        logits = [math.log(0.6), math.log(0.3), math.log(0.1)]
        cold = [0, 0, 0]
        hot = [0, 0, 0]
        rng = random.Random(5)
        for _ in range(4000):
            cold[G.sample_next(logits, 0.3, None, rng)] += 1
            hot[G.sample_next(logits, 3.0, None, rng)] += 1
        self.assertGreater(cold[0], 3600, "low temperature should almost always pick the top token")
        self.assertGreater(hot[2], 800, "high temperature should flatten the distribution")

    def test_top_k_and_exact_walk(self):
        rng = random.Random(6)
        for _ in range(500):
            self.assertIn(G.sample_next([3.0, 1.0, 2.9, -1.0], 1.0, 2, rng), (0, 2))

        class Fixed:
            def __init__(self, r):
                self.r = r

            def random(self):
                return self.r
        logits = [math.log(0.2), math.log(0.5), math.log(0.3)]     # order by logit: 1, 2, 0
        self.assertEqual(G.sample_next(logits, 1.0, None, Fixed(0.10)), 1)
        self.assertEqual(G.sample_next(logits, 1.0, None, Fixed(0.60)), 2)
        self.assertEqual(G.sample_next(logits, 1.0, None, Fixed(0.95)), 0)


class Task06_Attention(unittest.TestCase):
    """Task 6 - attention_head (lesson 3)"""

    def test_values_by_hand(self):
        q = Tensor([[1.0, 0.0], [0.0, 1.0]])
        k = Tensor([[1.0, 0.0], [1.0, 0.0]])
        v = Tensor([[1.0, 2.0], [3.0, 4.0]])
        out = G.attention_head(q, k, v).data
        self.assertAlmostEqual(out[0][0], 1.0, places=9)     # row 0 sees only position 0
        self.assertAlmostEqual(out[0][1], 2.0, places=9)
        # row 1: scores q1.k = 0 and 0, so equal weights: the mean of both value rows
        self.assertAlmostEqual(out[1][0], 2.0, places=9)
        self.assertAlmostEqual(out[1][1], 3.0, places=9)

    def test_scaling_by_sqrt_d(self):
        q = Tensor([[0.0] * 4, [2.0, 0.0, 0.0, 0.0]])
        k = Tensor([[2.0, 0.0, 0.0, 0.0], [0.0] * 4])
        v = Tensor([[1.0, 0, 0, 0], [0.0, 0, 0, 0]])
        out = G.attention_head(q, k, v).data
        w0 = math.exp(4 / 2) / (math.exp(4 / 2) + 1)          # score 4, scaled by 1/sqrt(4)
        self.assertAlmostEqual(out[1][0], w0, places=9)

    def test_causal_and_gradients(self):
        rng = random.Random(1)
        q, k, v = (Tensor.randn(5, 4, rng) for _ in range(3))
        out = G.attention_head(q, k, v)
        v2 = Tensor([row[:] for row in v.data], requires_grad=True)
        v2.data[4] = [9.0, 9.0, 9.0, 9.0]
        out2 = G.attention_head(q, k, v2)
        for i in range(4):
            for a, b in zip(out.data[i], out2.data[i]):
                self.assertAlmostEqual(a, b, places=12, msg="a position must not see later positions")
        cross_entropy(out, [0, 1, 2, 3, 0]).backward()
        self.assertIsNotNone(q.grad, "use robolib.tensor operations so gradients reach q")
        self.assertIsNotNone(v.grad)


def reference_forward(m, ids):
    T = len(ids)
    x = embedding(m.tok_emb, ids) + embedding(m.pos_emb, list(range(T)))
    h = layer_norm(x, m.ln1_g, m.ln1_b)
    q, k, v = h @ m.Wq, h @ m.Wk, h @ m.Wv
    hd = m.d // m.n_heads
    heads = []
    for i in range(m.n_heads):
        a, b = i * hd, (i + 1) * hd
        w = softmax((q.cols(a, b) @ k.cols(a, b).T) * (1 / math.sqrt(hd)), causal=True)
        heads.append(w @ v.cols(a, b))
    x = x + concat_cols(heads) @ m.Wo
    h = layer_norm(x, m.ln2_g, m.ln2_b)
    x = x + ((h @ m.W1 + m.b1).relu() @ m.W2 + m.b2)
    return layer_norm(x, m.lnf_g, m.lnf_b) @ m.W_out


class Task07_Forward(unittest.TestCase):
    """Task 7 - TinyGPT.forward (lesson 3)"""

    def setUp(self):
        self.m = G.TinyGPT(11, d_model=8, context=6, n_heads=2, rng=random.Random(3))

    def test_shape(self):
        out = self.m.forward([1, 2, 3, 4])
        self.assertEqual(out.shape, (4, 11))
        self.assertEqual(self.m.forward([5]).shape, (1, 11))

    def test_matches_reference(self):
        ids = [3, 1, 4, 1, 5, 9]
        got, want = self.m.forward(ids).data, reference_forward(self.m, ids).data
        for gr, wr in zip(got, want):
            for a, b in zip(gr, wr):
                self.assertAlmostEqual(a, b, places=9)

    def test_causal(self):
        a = self.m.forward([1, 2, 3, 4, 5]).data
        b = self.m.forward([1, 2, 3, 7, 8]).data
        for i in range(3):
            for x, y in zip(a[i], b[i]):
                self.assertAlmostEqual(x, y, places=12, msg="logits at a position must not depend on later tokens")
        self.assertNotAlmostEqual(a[3][0], b[3][0], places=6)

    def test_gradients_reach_every_parameter(self):
        cross_entropy(self.m.forward([1, 2, 3, 4]), [2, 3, 4, 5]).backward()
        for i, p in enumerate(self.m.parameters()):
            self.assertIsNotNone(p.grad, "parameter %d got no gradient" % i)


class Task08_Train(unittest.TestCase):
    """Task 8 - train (lesson 4)"""

    def test_loss_goes_down_and_history(self):
        train, val = small_corpus()
        t = G.BPETokenizer()
        tr = t.train(train, 40)
        va = t.encode(val)
        m = G.TinyGPT(len(t.vocab), d_model=8, context=8, n_heads=2, rng=random.Random(0))
        before = G.estimate_loss(m, va)
        seen = []
        hist = G.train(m, tr, va, steps=60, batch_size=2, lr=0.02, eval_every=25, rng=random.Random(2), log=seen.append)
        self.assertEqual([h[0] for h in hist], [25, 50, 60])
        self.assertEqual(seen, hist)
        self.assertLess(hist[-1][2], before - 0.5, "validation loss should fall clearly in 60 steps")

    def test_learning_rate_decays(self):
        train, val = small_corpus()
        t = G.BPETokenizer()
        tr = t.train(train, 30)
        m = G.TinyGPT(len(t.vocab), d_model=4, context=4, n_heads=1, rng=random.Random(0))
        import robolib.tensor as RT
        made = []
        orig = RT.Adam.__init__

        def spy(self, *a, **k):
            orig(self, *a, **k)
            made.append(self)
        G.Adam.__init__ = spy
        try:
            G.train(m, tr, t.encode(val), steps=10, batch_size=1, lr=0.05, eval_every=10)
        finally:
            G.Adam.__init__ = orig
        self.assertEqual(len(made), 1, "create one Adam optimizer before the loop")
        self.assertAlmostEqual(made[0].lr, 0.005, places=9)
        self.assertEqual(made[0].t, 10, "call opt.step() once per step")


class Task09_Generate(unittest.TestCase):
    """Task 9 - generate (lesson 4)"""

    def setUp(self):
        self.tok = G.BPETokenizer()
        self.tok.train("go left\ngo right\ngo left\n", 12)

    def test_greedy_bigram_completes_a_line(self):
        tr = self.tok.encode("go left\ngo right\ngo left\n")
        lm = G.BigramLM().fit(tr, len(self.tok.vocab), alpha=0.01)
        out = G.generate(lm, self.tok, "\n", max_tokens=20, temperature=0)
        self.assertNotIn("\n", out)
        self.assertTrue(out.startswith("go "), out)

    def test_stops_at_newline_and_max_tokens(self):
        class Always:
            def __init__(self, tid, V):
                self.tid, self.V = tid, V

            def next_logits(self, ctx):
                return [10.0 if i == self.tid else 0.0 for i in range(self.V)]
        V = len(self.tok.vocab)
        nl = self.tok.stoi["\n"]
        self.assertEqual(G.generate(Always(nl, V), self.tok, "go", 10, temperature=0), "")
        g = self.tok.stoi["g"]
        self.assertEqual(G.generate(Always(g, V), self.tok, "go", 5, temperature=0), "ggggg")

    def test_returns_only_new_text(self):
        class Fixed:
            def __init__(self, seq, V):
                self.seq, self.V, self.calls = list(seq), V, []

            def next_logits(self, ctx):
                self.calls.append(list(ctx))
                t = self.seq.pop(0)
                return [10.0 if i == t else 0.0 for i in range(self.V)]
        V = len(self.tok.vocab)
        ids = self.tok.encode("left")
        m = Fixed(ids + [self.tok.stoi["\n"]], V)
        self.assertEqual(G.generate(m, self.tok, "go ", 10, temperature=0), "left")
        self.assertEqual(m.calls[1], self.tok.encode("go ") + ids[:1], "the context must grow with each new token")


if __name__ == "__main__":
    unittest.main()
