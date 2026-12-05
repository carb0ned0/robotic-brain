# Project 12: A tiny GPT

You will build `tiny_gpt.py`, a complete language model in plain Python. It has the same parts as the models behind modern chat assistants, at a scale of thousands of parameters instead of billions. It learns the language of warehouse robot commands ("bring the red crate to dock 2 then turn left") and writes new ones. You write each piece:

- a byte-pair-encoding (BPE) tokenizer
- a bigram baseline
- sampling with temperature and top-k
- causal self-attention
- a one-block transformer
- its training loop
- text generation

The matrix maths and the gradients come from `robolib/tensor.py`. It is a small autograd library, the same idea as your Project 10 engine but with whole matrices as nodes, so you only write forward passes.

**File you edit:** `tiny_gpt.py` (Tasks 1–9).
**Files you can read but should not edit:**
- `tests/`, `solution/` and `demo.py`
- `../robolib/tensor.py`: the matrix autograd library. It is worth reading, and it has under 300 lines.
- `../robolib/textlib.py`: generates the commands and checks their grammar.

## How to work

1. In the app, open this project's workspace and press **Run tests**. On a laptop, run `python3 check.py p12` from the `projects` folder. Every task fails at first. That is expected.
2. Work through the tasks in order. Replace each `raise NotImplementedError(...)` line with your code and run the tests again. Add `-v` on a laptop for details.
3. Try things by hand as you go. In the playground or a Python prompt, train the tokenizer: `from tiny_gpt import BPETokenizer`, `t = BPETokenizer()`, `t.train(open("p12_tiny_gpt/README.md").read(), 120)`. Then print `t.vocab` and see which pieces it learned first.
4. Stuck for more than 20 minutes? Re-read the lesson section, work the example in the docstring by hand, then peek at `solution/`.

## Tasks

| Task | Lesson | What you write |
|---|---|---|
| 1 | 1 | `get_pair_counts` and `merge`: the two steps of byte-pair encoding |
| 2 | 1 | `BPETokenizer.train`: learn merges until the vocabulary is the right size, never across line breaks |
| 3 | 1 | `encode` (apply merges, earliest first) and `decode` |
| 4 | 2 | `BigramLM.fit` and `loss`: counts with add-alpha smoothing, and cross-entropy |
| 5 | 2 | `sample_next`: greedy, temperature and top-k sampling |
| 6 | 3 | `attention_head`: causal scaled dot-product attention |
| 7 | 3 | `TinyGPT.forward`: embeddings, multi-head attention, MLP, residuals and layer norms |
| 8 | 4 | `train`: random windows, mini-batches, Adam with learning-rate decay, validation loss |
| 9 | 4 | `generate`: sample one token at a time until a line ends |

## The demo

When all nine tasks pass, run:

```console
python3 p12_tiny_gpt/demo.py --open
```

In the app, press **Run demo** in the workspace. Training takes about 45 seconds on a laptop, and longer in the app's built-in Python. Add `--steps 300` for a quicker, weaker run.

The demo generates 1,500 commands and holds back 150 lines for validation. It trains a 64-token BPE vocabulary, which shrinks the training text from 51,729 characters to 22,265 tokens. It then compares two models (reference solution):

| Model | Parameters | Validation loss (nats per token) | Perplexity | Generated lines that are valid commands |
|---|---|---|---|---|
| Bigram (counts) | 4,096 | 1.256 | 3.51 | 17 of 60 |
| TinyGPT: one block, 2 heads, d = 16, context 16 | 5,552 | 0.670 | 1.95 | 52 of 60 |

The bigram model only sees the previous token, so it forgets what it was saying: "cellut the batt then turyel to dock 3". The transformer attends to every earlier token in the line, so it mostly keeps sentences grammatical. "Valid" is checked against the exact grammar in `textlib.is_valid`. About three quarters of the GPT's valid lines (39 of 52) are exact copies of training lines, which is not surprising for such a small, repetitive language. The rest are new combinations. The report in `p12_tiny_gpt/out/tiny_gpt_report.html` also shows the loss curve and the attention maps of both heads. Add `--solution` to see the finished report.

## Stretch goals

- **Bigger is better, to a point.** Try `d_model=32`, `n_heads=4`, or two transformer blocks (write a `Block` class). Plot validation loss against parameter count and training time.
- **Tokenizer size.** Try vocabularies of 30 (nearly characters), 64 and 120. How do sequence length, training time and generated quality change?
- **Temperature sweep.** Generate 100 lines at temperatures 0.2, 0.5, 0.8, 1.2 and 2.0. Plot validity and the number of distinct lines. Where is the sweet spot?
- **Prompting.** Generate after the prompt `"bring the "`. Does the model always finish with "to dock N"?
- **Memorisation.** Count how many generated lines appear exactly in the training data, for 100, 300 and 900 training steps.
- **A command parser.** Turn generated lines into robot actions with a regular expression, and run them in the simulator from Project 8.

## Portfolio angle

"I built a GPT from scratch" is a common claim. "I built a GPT from scratch, including the tokenizer, with a baseline and a grammar-based evaluation" is a rarer one. Put `tiny_gpt.py` and the report on GitHub. Explain the causal mask in the README and show the attention maps. A fair résumé line: "Implemented a GPT-style transformer from scratch in Python (BPE tokenizer, multi-head causal attention, layer norm, Adam): it nearly halved the validation loss of a bigram baseline (1.26 to 0.67 nats per token) and generated grammatically valid robot commands 87% of the time, against 28% for the baseline."
