"""Project 11 demo: find the red box, see edges, and train a tiny CNN with YOUR vision.py.

Run it from the projects folder:
    python3 p11_vision/demo.py              uses YOUR code
    python3 p11_vision/demo.py --solution   uses the reference solution
Add --open to open the report in your browser automatically.
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from robolib import use_project                                   # noqa: E402
from robolib.plot import Figure, save_html                         # noqa: E402
from robolib.vision import render_scene, shapes_dataset           # noqa: E402

SOLUTION = use_project(__file__)
HERE = Path(__file__).resolve().parent
OUT = HERE / "out"


def box_outline(f, box, height, color, label=None):
    x0, y0, x1, y1 = box
    f.polygon([(x0, height - y0), (x1 + 1, height - y0), (x1 + 1, height - y1 - 1), (x0, height - y1 - 1)],
              fill="none", stroke=color, label=label)


def pixel_softmax(Xtr, ytr, Xte, yte, epochs, lr, rng):
    """A baseline with no convolution: softmax regression on the 64 raw pixels."""
    n = len(Xtr[0]) * len(Xtr[0][0])
    W = [[0.0] * n for _ in range(3)]
    b = [0.0] * 3
    flat = lambda img: [v for row in img for v in row]
    order = list(range(len(Xtr)))
    for _ in range(epochs):
        rng.shuffle(order)
        for i in order:
            x = flat(Xtr[i])
            z = [b[c] + sum(w * v for w, v in zip(W[c], x)) for c in range(3)]
            m = max(z)
            e = [math.exp(v - m) for v in z]
            p = [v / sum(e) for v in e]
            for c in range(3):
                d = p[c] - (1.0 if c == ytr[i] else 0.0)
                b[c] -= lr * d
                W[c] = [w - lr * d * v for w, v in zip(W[c], x)]
    correct = 0
    for img, t in zip(Xte, yte):
        x = flat(img)
        z = [b[c] + sum(w * v for w, v in zip(W[c], x)) for c in range(3)]
        correct += z.index(max(z)) == t
    return correct / len(Xte)


def main():
    import vision as V
    OUT.mkdir(exist_ok=True)
    figs, notes = [], []

    # 1. find the red box under different lighting
    rows = [["Scene", "light", "true centre (u)", "found centre (u)", "bearing", "blob area"]]
    for k, (seed, light) in enumerate([(1, 1.0), (2, 0.55), (4, 0.8), (7, 1.3)]):
        img, info = render_scene(seed=seed, light=light)
        H, W = len(img), len(img[0])
        mask = V.color_mask(img, 345, 15, s_min=0.45, v_min=0.25)               # Task 2
        blobs = V.connected_components(mask, min_area=12)                       # Task 3
        title = "Scene %d: light x%.2f" % (k + 1, light)
        f = Figure(title, "u (pixels)", "", width=420, height=340, equal=True)
        f.image(img)
        if blobs:
            b = blobs[0]
            bear = V.pixel_to_bearing(b["centroid"][0], W)                       # Task 4
            f.title = "%s: turn %.1f deg %s" % (title, abs(math.degrees(bear)), "left" if bear > 0 else "right")
            box_outline(f, b["bbox"], H, "#12a150", "found")
            rows.append([str(k + 1), "%.2f" % light, "%.1f" % info["centre"][0], "%.1f" % b["centroid"][0],
                         "%+.1f deg" % math.degrees(bear), str(b["area"])])
        else:
            rows.append([str(k + 1), "%.2f" % light, "%.1f" % info["centre"][0], "not found", "-", "0"])
        figs.append(f)

    # 2. edges
    img, _ = render_scene(seed=1)
    gray = V.to_gray(img)                                                       # Task 1
    gx, gy, mag = V.sobel(gray)                                                 # Task 6
    top = max(max(r) for r in mag) or 1.0
    f = Figure("Sobel edges of scene 1 (bright = strong)", "", "", width=420, height=340, equal=True)
    f.image([[min(1.0, v / top * 1.6) for v in r] for r in mag])
    figs.append(f)

    # 3. a tiny CNN that recognises shapes
    X, y, names = shapes_dataset(450, seed=1)
    Xtr, ytr, Xte, yte = X[:300], y[:300], X[300:], y[300:]
    model = V.TinyCNN(n_filters=4, size=8, n_classes=3, rng=random.Random(2))   # Tasks 5, 7, 8
    hist = V.train_cnn(model, Xtr, ytr, epochs=12, lr=0.05, rng=random.Random(3))   # Task 9
    conf = [[0] * 3 for _ in range(3)]
    for img2, t in zip(Xte, yte):
        conf[t][model.predict(img2)] += 1
    acc = sum(conf[i][i] for i in range(3)) / len(yte)
    base = pixel_softmax(Xtr, ytr, Xte, yte, 12, 0.05, random.Random(3))
    f = Figure("TinyCNN training loss", "epoch", "mean cross-entropy", height=300)
    f.line(list(range(1, len(hist) + 1)), hist, color="#ff5a1f")
    figs.append(f)
    f = Figure("The 4 learned 3x3 filters (light = positive)", "", "",
               width=560, height=220, equal=True)
    for k in range(model.n_filters):
        kern = model.K[k]
        lo, hi = min(min(r) for r in kern), max(max(r) for r in kern)
        f.image([[(v - lo) / ((hi - lo) or 1) for v in r] for r in kern], x0=4 * k)
    figs.append(f)
    f = Figure("Three test images and what the CNN says", "", "", width=560, height=240, equal=True)
    for k in range(3):
        f.image(Xte[k], x0=10 * k)
        f.text(10 * k, 9.2, "%s -> %s" % (names[yte[k]], names[model.predict(Xte[k])]), size=12)
    figs.append(f)

    # 4. detection clean-up with non-maximum suppression
    img, info = render_scene(seed=4, light=0.8)
    H = len(img)
    rng = random.Random(5)
    x0, y0, x1, y1 = info["box"]
    cands, scores = [], []
    for _ in range(6):
        j = lambda v: v + rng.randint(-2, 2)
        cands.append((j(x0), j(y0), j(x1), j(y1)))
        scores.append(round(rng.uniform(0.55, 0.95), 2))
    cands.append((60, 14, 68, 22))
    scores.append(0.62)
    keep = V.nms(cands, scores, 0.5)                                            # Task 10
    f = Figure("Boxes before (grey) and after NMS (green)", "", "", width=420, height=340, equal=True)
    f.image(img)
    for i, bx in enumerate(cands):
        box_outline(f, bx, H, "#12a150" if i in keep else "#bbbbbb")
    figs.append(f)

    table = rows
    n_cnn = model.n_filters * 10 + model.n_features * 3 + 3
    n_soft = 64 * 3 + 3
    notes += ["Computed with vision.py (%s)." % ("the reference solution" if SOLUTION else "your code"),
              "Red box finder: HSV mask with hue 345 to 15 degrees, saturation at least 0.45, brightness at least "
              "0.25, then the biggest 4-connected blob. Because hue does not change when the light gets dimmer or "
              "brighter, the same thresholds work in all four scenes. The orange crate and the cardboard box "
              "have hues near 30 degrees and are ignored.",
              "TinyCNN: 4 filters of 3x3, ReLU, 2x2 max pooling, a dense layer to 3 classes: %d parameters. "
              "Test accuracy on 150 new images: %.3f (%d mistakes). A softmax classifier on the raw 64 pixels, "
              "trained the same way, has %d parameters and scores %.3f (%d mistakes). The shapes move around "
              "the image; the convolution reuses the same small detectors at every position, so it needs fewer "
              "weights and makes fewer mistakes." % (n_cnn, acc, round((1 - acc) * len(yte)), n_soft, base,
                                                     round((1 - base) * len(yte))),
              "Confusion matrix (rows: true square, plus, cross; columns: predicted): %s." % conf,
              "Non-maximum suppression kept %d of %d boxes (IoU threshold 0.5): one for the red box and one "
              "false alarm with a low score, which a confidence threshold would remove." % (len(keep), len(cands))]
    path = save_html(OUT / "vision_report.html", figs, title="Robot vision, from pixels to a tiny CNN",
                     notes=notes, table=table, open_browser="--open" in sys.argv)
    print("Red box found in %d of 4 scenes; TinyCNN test accuracy %.3f (raw-pixel softmax %.3f); NMS kept %d of %d boxes."
          % (sum(1 for r in rows[1:] if r[3] != "not found"), acc, base, len(keep), len(cands)))
    print("Report written to:", path)


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as e:
        print("Not yet! The demo needs every task finished. The first unfinished one it reached: %s" % e)
        print("Run 'python3 check.py p11' to see progress, or add --solution to see the finished report.")
