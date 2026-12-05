"""Project 12: a tiny GPT that writes robot commands (Tasks 1 to 9).

Fill in each function or method. Delete the `raise NotImplementedError(...)` line and write
your code in its place. Check your work from the projects folder with:

    python3 check.py p12

You build every piece of a language model: a byte-pair-encoding tokenizer, a bigram baseline,
sampling with temperature, causal self-attention, a one-block transformer, its training loop and
text generation. The matrix maths and gradients come from robolib.tensor (a small autograd library
like the one you wrote in Project 10, but on whole matrices), so you only write forward passes.

Text comes from robolib.textlib.robot_commands(): lines such as
    "bring the red crate to dock 2 then turn left"
Only the standard library is used. Each docstring says exactly what to return, with an example.
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from robolib.tensor import Tensor, Adam, softmax, layer_norm, embedding, concat_cols, cross_entropy  # noqa: E402


# ---------------------------------------------------------------- lesson 1: tokens

def get_pair_counts(ids):
    """Task 1 (lesson 1), part 1. Count how often each adjacent pair of token ids occurs.

    Return a dict {(a, b): count}. Example: get_pair_counts([1, 2, 1, 2, 3]) == {(1, 2): 2, (2, 1): 1, (2, 3): 1}
    """
    raise NotImplementedError("Task 1: get_pair_counts")


def merge(ids, pair, new_id):
    """Task 1 (lesson 1), part 2. Replace every occurrence of `pair` (two adjacent ids) with new_id.

    Scan left to right; after a merge, continue after the merged pair (no overlaps).
    Return a new list. Examples: merge([1, 2, 3, 1, 2], (1, 2), 9) == [9, 3, 9];
    merge([5, 5, 5], (5, 5), 7) == [7, 5]
    """
    raise NotImplementedError("Task 1: merge")


class BPETokenizer:
    """Byte-pair encoding over characters.

    After train():
      self.vocab   dict id -> string (ids 0..n_chars-1 are single characters, sorted; merges follow)
      self.stoi    dict character -> id, for the single characters
      self.merges  dict (a, b) -> new id, in the order they were learned
    """

    def __init__(self):
        self.vocab, self.stoi, self.merges = {}, {}, {}

    def train(self, text, vocab_size):
        """Task 2 (lesson 1). Learn merges from `text` until the vocabulary has vocab_size entries.

        1. The base vocabulary is the sorted set of characters in text: vocab[i] = char, stoi[char] = i.
        2. ids = the text as base ids.
        3. Repeat while len(vocab) < vocab_size:
             count pairs, IGNORING any pair that contains the newline id (merges never cross lines);
             stop if no pair is left or the best count is below 2;
             best = the most frequent pair (ties: the smallest pair, comparing (a, b));
             new id = len(vocab); merge it into ids; record merges[best] and
             vocab[new] = vocab[a] + vocab[b].
        Return the final list of ids for the text.
        Example: train("aaab", 10) gives vocab {0: "a", 1: "b", 2: "aa"} and returns [2, 0, 1]
        (after that the best pair occurs only once, so training stops).
        """
        raise NotImplementedError("Task 2: BPETokenizer.train")

    def encode(self, text):
        """Task 3 (lesson 1), part 1. Turn text into token ids with the learned merges.

        Start from character ids. Repeatedly find, among the adjacent pairs present, the one that was
        learned EARLIEST (smallest merge id) and merge it; stop when no present pair was learned.
        Raises KeyError for a character not seen in training (that is fine).
        Example: after train("aaab", 10), encode("aaaa") == [2, 2] and encode("ba") == [1, 0]
        """
        raise NotImplementedError("Task 3: BPETokenizer.encode")

    def decode(self, ids):
        """Task 3 (lesson 1), part 2. Turn token ids back into text: join the vocab strings.

        decode(encode(s)) == s for any text made of known characters.
        """
        raise NotImplementedError("Task 3: BPETokenizer.decode")


# ---------------------------------------------------------------- lesson 2: predicting the next token

class BigramLM:
    """The simplest language model: the next token depends only on the current one."""

    def fit(self, ids, vocab_size, alpha=0.1):
        """Task 4 (lesson 2), part 1. Count next-token frequencies, with add-alpha smoothing.

        self.V = vocab_size. self.logp[a][b] = log( (count(a then b) + alpha) / (count(a then anything) + alpha * V) ).
        Return self. Example: fit([0, 1, 0, 1], 2, alpha=0) gives logp[0][1] == 0.0 (probability 1)
        """
        raise NotImplementedError("Task 4: BigramLM.fit")

    def loss(self, ids):
        """Task 4 (lesson 2), part 2. Mean negative log-likelihood (cross-entropy, in nats) of each
        next token: -(1/(n-1)) * sum of logp[ids[i]][ids[i+1]] for i = 0..n-2.
        perplexity = exp(loss).
        """
        raise NotImplementedError("Task 4: BigramLM.loss")

    def next_logits(self, context):
        """Log-probabilities of the next token given the last token of `context` (provided)."""
        return self.logp[context[-1]]


def sample_next(logits, temperature=1.0, top_k=None, rng=None):
    """Task 5 (lesson 2). Pick the next token id from a list of logits.

    - temperature <= 0: return the index of the largest logit (greedy; ties: the smallest index).
    - Otherwise divide every logit by temperature; if top_k is set, keep only the top_k largest
      (ties: smaller index first); turn the kept ones into probabilities with a softmax
      (subtract the max first); then draw one with r = rng.random():
      walk the kept ids in order of decreasing logit and return the first id whose
      cumulative probability exceeds r.
    rng defaults to the random module. Example: sample_next([0.0, 5.0, 1.0], 0) == 1
    """
    raise NotImplementedError("Task 5: sample_next")


# ---------------------------------------------------------------- lesson 3: attention and the transformer

def attention_head(q, k, v):
    """Task 6 (lesson 3). Causal scaled dot-product attention for one head.

    q, k, v are Tensors of shape T x d (one row per position). Return the T x d Tensor
        softmax( (q @ k.T) * (1 / sqrt(d)), causal=True ) @ v
    using robolib.tensor operations, so gradients flow. Row i of the result mixes the value rows
    0..i, weighted by how well query i matches each key.
    """
    raise NotImplementedError("Task 6: attention_head")


class TinyGPT:
    """A one-block GPT: embeddings, causal multi-head self-attention and an MLP, each with a residual
    connection and a pre-layer-norm, then a final layer norm and a linear map to vocabulary logits."""

    def __init__(self, vocab_size, d_model=16, context=16, n_heads=2, rng=None):
        rng = rng or random.Random(0)
        assert d_model % n_heads == 0
        self.V, self.d, self.context, self.n_heads = vocab_size, d_model, context, n_heads
        d = d_model
        R = lambda r, c, s=None: Tensor.randn(r, c, rng, scale=s)
        ones = lambda: Tensor([[1.0] * d], requires_grad=True)
        zeros = lambda c: Tensor.zeros(1, c, requires_grad=True)
        self.tok_emb, self.pos_emb = R(vocab_size, d, 0.3), R(context, d, 0.3)
        self.ln1_g, self.ln1_b = ones(), zeros(d)
        self.Wq, self.Wk, self.Wv, self.Wo = R(d, d), R(d, d), R(d, d), R(d, d)
        self.ln2_g, self.ln2_b = ones(), zeros(d)
        self.W1, self.b1, self.W2, self.b2 = R(d, 4 * d), zeros(4 * d), R(4 * d, d), zeros(d)
        self.lnf_g, self.lnf_b = ones(), zeros(d)
        self.W_out = R(d, vocab_size)

    def parameters(self):
        return [self.tok_emb, self.pos_emb, self.ln1_g, self.ln1_b, self.Wq, self.Wk, self.Wv, self.Wo,
                self.ln2_g, self.ln2_b, self.W1, self.b1, self.W2, self.b2, self.lnf_g, self.lnf_b, self.W_out]

    def n_params(self):
        return sum(p.shape[0] * p.shape[1] for p in self.parameters())

    def forward(self, ids):
        """Task 7 (lesson 3). Logits for every position: a Tensor of shape len(ids) x V.

        ids has at most self.context entries. With T = len(ids) and hd = d // n_heads:
          x = embedding(tok_emb, ids) + embedding(pos_emb, [0, 1, ..., T-1])
          h = layer_norm(x, ln1_g, ln1_b)
          q, k, v = h @ Wq, h @ Wk, h @ Wv
          head i uses columns i*hd .. (i+1)*hd - 1 of q, k and v (Tensor.cols) and attention_head
          x = x + concat_cols([head outputs]) @ Wo                         (residual)
          h = layer_norm(x, ln2_g, ln2_b)
          x = x + ((h @ W1 + b1).relu() @ W2 + b2)                         (residual)
          return layer_norm(x, lnf_g, lnf_b) @ W_out
        """
        raise NotImplementedError("Task 7: TinyGPT.forward")

    def next_logits(self, context):
        """Logits (a plain list) for the token after `context`, using its last self.context ids (provided)."""
        return self.forward(context[-self.context:]).data[-1]


# ---------------------------------------------------------------- lesson 4: training and generation

def estimate_loss(model, ids, max_windows=60):
    """Mean cross-entropy over up to max_windows evenly spaced windows of ids (provided)."""
    C = model.context
    starts = list(range(0, len(ids) - C - 1, max(1, (len(ids) - C - 1) // max_windows)))[:max_windows]
    return sum(cross_entropy(model.forward(ids[s:s + C]), ids[s + 1:s + C + 1]).item() for s in starts) / len(starts)


def train(model, train_ids, val_ids, steps=900, batch_size=4, lr=0.01, eval_every=100, rng=None, log=None):
    """Task 8 (lesson 4). Train with Adam on random windows; return the history.

    opt = Adam(model.parameters(), lr=lr). For step = 1..steps:
      opt.zero_grad()
      repeat batch_size times: pick s = rng.randrange(len(train_ids) - C - 1) with C = model.context,
        x = train_ids[s:s+C], y = train_ids[s+1:s+C+1] (y is x shifted by one: the next tokens),
        loss = cross_entropy(model.forward(x), y) * (1 / batch_size); loss.backward()
      opt.lr = lr * (1 - 0.9 * step / steps)       (linear decay to a tenth)
      opt.step()
      every eval_every steps (and at the last step) append
        (step, the batch's total training loss, estimate_loss(model, val_ids)) to the history,
        and call log(that tuple) if log is given.
    rng defaults to random.Random(1). Return the history list.
    """
    raise NotImplementedError("Task 8: train")


def generate(model, tokenizer, prompt="\n", max_tokens=40, temperature=0.8, top_k=None, rng=None):
    """Task 9 (lesson 4). Generate one line of text after `prompt`.

    ids = tokenizer.encode(prompt). Repeat up to max_tokens times:
      nxt = sample_next(model.next_logits(ids), temperature, top_k, rng)
      stop (without adding it) if the token's text contains a newline; otherwise append it.
    Return the decoded text of the NEW tokens only. Works with any model that has next_logits
    (TinyGPT or BigramLM).
    """
    raise NotImplementedError("Task 9: generate")
