"""Project 10 demo: train a lidar obstacle classifier with YOUR autograd engine.

Run it from the projects folder:
    python3 p10_autograd/demo.py              uses YOUR engine.py
    python3 p10_autograd/demo.py --solution   uses the reference solution
Add --open to open the report in your browser automatically. It takes one to two minutes:
your engine builds a graph node for every multiplication, so be patient.

The robot's forward lidar has 16 beams over 120 degrees. The label says whether an obstacle
lies within 1.2 m in its path. Two models are trained with the same engine:
  * a linear model (MLP with no hidden layer, which is logistic regression), and
  * an MLP with one hidden layer of 8 tanh units,
with Adam, mini-batches and early stopping (Tasks 1-8), after a gradient check (Task 9).
"""
import math
import random
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from robolib import use_project                        # noqa: E402
from robolib.data import lidar_obstacles                # noqa: E402
from robolib.plot import Figure, save_html              # noqa: E402

SOLUTION = use_project(__file__)
HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
BEAMS = 16


def prep(X):
    return [[r / 4.0 - 0.5 for r in row] for row in X]            # ranges 0..4 m to about -0.5..0.5


def scores(E, model, X, y):
    probs = [1 / (1 + math.exp(-max(-60, min(60, model(x)[0].data)))) for x in X]
    pred = [1 if p >= 0.5 else 0 for p in probs]
    tp = sum(1 for p, t in zip(pred, y) if p and t)
    fp = sum(1 for p, t in zip(pred, y) if p and not t)
    fn = sum(1 for p, t in zip(pred, y) if not p and t)
    acc = sum(1 for p, t in zip(pred, y) if p == t) / len(y)
    prec = tp / (tp + fp) if tp + fp else 0.0
    rec = tp / (tp + fn) if tp + fn else 0.0
    return acc, prec, rec, pred


def scan_figure(title, scans, labels, preds):
    f = Figure(title, "x (m), robot facing up", "y (m)", equal=True, height=380, xlim=(-4, 4), ylim=(-0.3, 4.2))
    f.polygon([(-0.3, 0), (0.3, 0), (0.3, 1.2), (-0.3, 1.2)], fill="rgba(29,91,189,0.10)", stroke="#1d5bbd",
              label="the robot's path, 1.2 m ahead")
    for k, (scan, lab, pr) in enumerate(zip(scans, labels, preds)):
        ox = -2.6 + 2.6 * k
        pts = []
        for i, r in enumerate(scan):
            ang = math.radians(-60 + 120 * i / (BEAMS - 1))
            pts.append((ox + r * math.sin(ang) * 0.5, r * math.cos(ang) * 0.5 + 0.2))
        color = "#12804a" if lab == pr else "#d1352b"
        f.path([(ox, 0.2)] + pts + [(ox, 0.2)], color=color, width=1.5)
        f.robot(ox, 0.2, math.pi / 2, size=0.25)
        f.text(ox - 0.9, 3.7, "truth %s, net %s" % ("obstacle" if lab else "clear", "obstacle" if pr else "clear"),
               size=11)
    return f


def main():
    import engine as E
    OUT.mkdir(exist_ok=True)
    X, y = lidar_obstacles(1000, seed=5)
    X = prep(X)
    Xtr, ytr, Xva, yva, Xte, yte = X[:600], y[:600], X[600:800], y[600:800], X[800:], y[800:]

    probe = E.MLP(BEAMS, [8, 1], rng=random.Random(1))
    worst = E.grad_check(lambda: E.bce_loss(probe, Xtr[:5], ytr[:5]), probe.parameters()[:40])   # Task 9

    results, curves = {}, {}
    for name, sizes in [("linear (logistic regression)", [1]), ("MLP, 8 hidden units", [8, 1])]:
        model = E.MLP(BEAMS, sizes, act="tanh", rng=random.Random(2))                           # Task 5
        opt = E.Adam(model.parameters(), lr=0.05)                                               # Task 7
        t0 = time.time()
        hist = E.train(model, Xtr, ytr, E.bce_loss, opt, epochs=40, batch_size=16, rng=random.Random(3),
                       X_val=Xva, y_val=yva, patience=None)                                        # Tasks 6, 8
        results[name] = (model, hist, time.time() - t0, len(model.parameters()))
        curves[name] = hist
        print("trained %s in %.0f s (best epoch %d)" % (name, time.time() - t0, hist["best_epoch"]))

    f1 = Figure("Training and validation loss (binary cross-entropy)", "epoch", "loss", height=340)
    for (name, hist), col in zip(curves.items(), ("#7d756c", "#ff5a1f")):
        ep = list(range(1, len(hist["train"]) + 1))
        f1.line(ep, hist["train"], label=name + ", training", color=col, dash="5 4")
        f1.line(ep, hist["val"], label=name + ", validation", color=col)
        f1.vline(hist["best_epoch"], color=col)
    base = 1 - sum(yte) / len(yte)
    rows = [["Model", "parameters", "best epoch", "test accuracy", "precision", "recall", "train time"]]
    preds = {}
    for name, (model, hist, secs, n_par) in results.items():
        acc, prec, rec, pred = scores(E, model, Xte, yte)
        preds[name] = pred
        rows.append([name, str(n_par), str(hist["best_epoch"]), "%.3f" % acc, "%.2f" % prec, "%.2f" % rec, "%.0f s" % secs])
    rows.append(["always 'clear'", "0", "-", "%.3f" % base, "-", "0.00", "-"])
    mlp_pred = preds["MLP, 8 hidden units"]
    lin_pred = preds["linear (logistic regression)"]
    picks = [i for i in range(len(yte)) if yte[i] == 1 and mlp_pred[i] == 1 and lin_pred[i] == 0][:1]
    picks += [i for i in range(len(yte)) if yte[i] == 0 and mlp_pred[i] == 0 and lin_pred[i] == 1][:1]
    picks += [i for i in range(len(yte)) if mlp_pred[i] != yte[i]][:1]
    picks = (picks + [0, 1, 2])[:3]
    raw = [[(v + 0.5) * 4 for v in Xte[i]] for i in picks]
    f2 = scan_figure("Three test scans (green: the MLP is right, red: it is wrong)", raw, [yte[i] for i in picks],
                     [mlp_pred[i] for i in picks])
    path = save_html(OUT / "autograd_report.html", [f1, f2], title="A lidar obstacle classifier, trained with your engine",
                     notes=["Computed with engine.py (%s)." % ("the reference solution" if SOLUTION else "your code"),
                            "Gradient check before training: the largest difference between autograd and numerical "
                            "gradients over 40 parameters was %.1e." % worst,
                            "1,000 simulated scans: 600 for training, 200 for validation (early stopping keeps the "
                            "best epoch), 200 for the final test. %.0f%% of test scans contain an obstacle in the "
                            "path, so a detector that always says 'clear' scores %.3f." % (100 * (1 - base), base),
                            "The linear model can only weigh each beam separately. The hidden layer can combine "
                            "beams, for example 'close AND near the middle', which is what the rule needs. The "
                            "scan pictures are drawn at half scale."],
                     table=rows, open_browser="--open" in sys.argv)
    print("Report written to: %s" % path)


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as e:
        print("Not yet! The demo needs every task finished. The first unfinished one it reached: %s" % e)
        print("Run 'python3 check.py p10' to see progress, or add --solution to see the finished report.")
        sys.exit(1)
