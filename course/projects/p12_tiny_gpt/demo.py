"""Project 12 demo: train YOUR tiny GPT on robot commands and compare it with a bigram model.

Run it from the projects folder:
    python3 p12_tiny_gpt/demo.py              uses YOUR code
    python3 p12_tiny_gpt/demo.py --solution   uses the reference solution
Add --open to open the report in your browser, or --steps 300 for a quicker, weaker run.
"""
import math
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from robolib import use_project                                            # noqa: E402
from robolib.plot import Figure, save_html                                  # noqa: E402
from robolib.textlib import robot_commands, split_lines, is_valid           # noqa: E402
from robolib.tensor import embedding, layer_norm, softmax                   # noqa: E402

SOLUTION = use_project(__file__)
HERE = Path(__file__).resolve().parent
OUT = HERE / "out"


def arg(name, default):
    return int(sys.argv[sys.argv.index(name) + 1]) if name in sys.argv else default


def attention_maps(model, ids):
    """Recompute the attention weights of each head for one input (for the picture only)."""
    T = len(ids)
    x = embedding(model.tok_emb, ids) + embedding(model.pos_emb, list(range(T)))
    h = layer_norm(x, model.ln1_g, model.ln1_b)
    q, k = h @ model.Wq, h @ model.Wk
    hd = model.d // model.n_heads
    maps = []
    for i in range(model.n_heads):
        a, b = i * hd, (i + 1) * hd
        maps.append(softmax((q.cols(a, b) @ k.cols(a, b).T) * (1 / math.sqrt(hd)), causal=True).data)
    return maps


def main():
    import tiny_gpt as G
    OUT.mkdir(exist_ok=True)
    steps = arg("--steps", 900)
    lines = robot_commands(1500, seed=0)
    train_text, val_text = split_lines(lines)
    tok = G.BPETokenizer()
    tr = tok.train(train_text, 64)                                          # Tasks 1-2
    va = tok.encode(val_text)                                               # Task 3
    V = len(tok.vocab)
    print("Tokenizer: %d characters -> %d tokens (vocabulary %d)" % (len(train_text), len(tr), V))

    bigram = G.BigramLM().fit(tr, V, alpha=0.1)                            # Task 4
    big_val = bigram.loss(va)
    print("Bigram validation loss %.3f (perplexity %.2f)" % (big_val, math.exp(big_val)))

    model = G.TinyGPT(V, d_model=16, context=16, n_heads=2, rng=random.Random(0))
    print("TinyGPT with %d parameters; training for %d steps (about a minute on a laptop)..." % (model.n_params(), steps))
    t0 = time.time()
    hist = G.train(model, tr, va, steps=steps, batch_size=4, lr=0.01, eval_every=100, rng=random.Random(1),
                   log=lambda h: print("  step %4d  train %.3f  validation %.3f  (%.0f s)" % (h[0], h[1], h[2], time.time() - t0)))
    secs = time.time() - t0
    gpt_val = hist[-1][2]

    rng = random.Random(7)
    n = 60
    gpt_lines = [G.generate(model, tok, "\n", 40, 0.8, None, rng) for _ in range(n)]       # Tasks 5, 9
    big_lines = [G.generate(bigram, tok, "\n", 40, 0.8, None, rng) for _ in range(n)]
    gpt_ok = sum(is_valid(l) for l in gpt_lines)
    big_ok = sum(is_valid(l) for l in big_lines)
    copied = sum(l in set(lines) for l in gpt_lines)

    figs = []
    f = Figure("Validation loss while training (lower is better)", "training step", "cross-entropy (nats per token)", height=320)
    f.line([h[0] for h in hist], [h[2] for h in hist], label="TinyGPT validation", color="#ff5a1f")
    f.line([h[0] for h in hist], [h[1] for h in hist], label="TinyGPT batch (training)", color="#f2b8a0", width=1.4)
    f.hline(big_val, label="bigram validation")
    figs.append(f)

    example = "bring the red crate to dock 2 then"
    ids = tok.encode(example)[-model.context:]
    words = [tok.vocab[i].replace(" ", "␣") for i in ids]
    for hi, amap in enumerate(attention_maps(model, ids)):
        T = len(ids)
        f = Figure("Head %d: where each token looks (rows: queries, top to bottom)" % (hi + 1), "", "",
                   width=560, height=360, equal=True)
        f.grid([amap[T - 1 - r] for r in range(T)], 0, 0, 1, 0.0, 1.0, (255, 90, 31))
        for j, w in enumerate(words):
            f.text(-0.2 - 0.32 * len(w), T - j - 0.75, w, size=10)
        figs.append(f)

    pieces = " | ".join(tok.vocab[i].replace(" ", "\u2423") for i in tok.encode("pick up the blue parcel then stop"))
    notes = ["Computed with tiny_gpt.py (%s)." % ("the reference solution" if SOLUTION else "your code"),
             "Corpus: 1,500 generated robot commands (1,350 for training, 150 held out). Your BPE tokenizer "
             "learned %d merges on top of %d characters, so the training text shrank from %d characters to %d "
             "tokens. 'pick up the blue parcel then stop' becomes: %s" % (V - len(set(train_text)), len(set(train_text)),
                                                                       len(train_text), len(tr), pieces),
             "Bigram model: validation loss %.3f nats per token (perplexity %.2f). TinyGPT (%d parameters, one "
             "transformer block, 2 heads, context 16) after %d steps in %.0f s: validation loss %.3f (perplexity %.2f)."
             % (big_val, math.exp(big_val), model.n_params(), steps, secs, gpt_val, math.exp(gpt_val)),
             "Generated lines that follow the command grammar exactly: bigram %d of %d, TinyGPT %d of %d. "
             "The bigram model only sees one token back, so it loses track mid-sentence. Attention lets the GPT "
             "look back at the whole line. %d of the GPT's lines are exact copies of training lines; the rest "
             "are new combinations." % (big_ok, n, gpt_ok, n, copied),
             "Attention maps: for the line '%s', each row is one token (a query) and shows how much weight it "
             "puts on itself and on every earlier token (the columns, in the same order from left to right). "
             "Nothing is to the right of the diagonal: a token never sees the future." % example,
             "Samples from TinyGPT: " + " / ".join(gpt_lines[:6]),
             "Samples from the bigram model: " + " / ".join(big_lines[:4])]
    table = [["Model", "Parameters", "Validation loss", "Perplexity", "Valid lines"],
             ["Bigram", str(V * V), "%.3f" % big_val, "%.2f" % math.exp(big_val), "%d / %d" % (big_ok, n)],
             ["TinyGPT", str(model.n_params()), "%.3f" % gpt_val, "%.2f" % math.exp(gpt_val), "%d / %d" % (gpt_ok, n)]]
    path = save_html(OUT / "tiny_gpt_report.html", figs, title="A tiny GPT that writes robot commands",
                     notes=notes, table=table, open_browser="--open" in sys.argv)
    print("Validation loss: bigram %.3f, TinyGPT %.3f. Valid lines: bigram %d/%d, TinyGPT %d/%d."
          % (big_val, gpt_val, big_ok, n, gpt_ok, n))
    print("TinyGPT says:", gpt_lines[0])
    print("Report written to:", path)


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as e:
        print("Not yet! The demo needs every task finished. The first unfinished one it reached: %s" % e)
        print("Run 'python3 check.py p12' to see progress, or add --solution to see the finished report.")
