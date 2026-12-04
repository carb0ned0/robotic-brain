"""Project 9 demo: machine learning on robot sensor data, evaluated honestly.

Run it from the projects folder:
    python3 p09_ml/demo.py              uses YOUR ml.py
    python3 p09_ml/demo.py --solution   uses the reference solution
Add --open to open the report in your browser automatically. It takes about 20 seconds.

1. Terrain from vibration and motor current with k-NN, with and without scaling (Tasks 1-3).
2. A battery-drain model from a fleet log, and how long a shift will last (Tasks 4, 5).
3. A wet-floor detector whose threshold is chosen on validation data for 90% recall (Tasks 6, 7).
4. A calibration curve for an infrared range sensor, with the degree and regularization
   chosen by cross-validation and one final test score (Tasks 8, 9).
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from robolib import use_project                                       # noqa: E402
from robolib.data import fleet_log, ir_sensor, ir_true_voltage, terrain, wet_floor   # noqa: E402
from robolib.plot import Figure, save_html                             # noqa: E402

SOLUTION = use_project(__file__)
HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
BATTERY_WH = 400.0
COLORS = {"tile": "#1d5bbd", "carpet": "#12804a", "gravel": "#ff5a1f"}


def terrain_part(M, rows, notes):
    X, y = terrain(80, seed=1)
    Xtr, Xte, ytr, yte = M.train_test_split(X, y, 0.25, random.Random(1))                      # Task 1
    raw = sum(M.knn_predict(Xtr, ytr, x, 5) == t for x, t in zip(Xte, yte)) / len(yte)        # Task 3
    sc = M.fit_scaler(Xtr)                                                                     # Task 2
    Str, Ste = M.apply_scaler(Xtr, sc), M.apply_scaler(Xte, sc)
    pred = [M.knn_predict(Str, ytr, x, 5) for x in Ste]
    scaled = sum(p == t for p, t in zip(pred, yte)) / len(yte)
    names = list(COLORS)
    conf = [[sum(1 for p, t in zip(pred, yte) if t == a and p == b) for b in names] for a in names]
    f = Figure("Terrain examples, standardized features (training set)", "vibration (standardized)",
               "motor current (standardized)", height=360, equal=True)
    for name in names:
        pts = [x for x, t in zip(Str, ytr) if t == name]
        f.scatter([p[0] for p in pts], [p[1] for p in pts], label=name, color=COLORS[name], r=3)
    wrong = [x for x, p, t in zip(Ste, pred, yte) if p != t]
    if wrong:
        f.scatter([p[0] for p in wrong], [p[1] for p in wrong], label="test mistakes", color="#17140f", r=5)
    rows.append(["Terrain k-NN (k = 5): accuracy raw / standardized", "%.2f / %.2f" % (raw, scaled)])
    notes.append("Terrain confusion matrix on the test set (rows = truth, columns = prediction, order tile, "
                 "carpet, gravel): %s." % "; ".join(" ".join(str(v) for v in r) for r in conf))
    return [f]


def battery_part(M, rows, notes):
    X, y = fleet_log(400, seed=2)
    Xtr, Xte, ytr, yte = M.train_test_split(X, y, 0.25, random.Random(2))
    sc = M.fit_scaler(Xtr)
    w, b = M.fit_linear(M.apply_scaler(Xtr, sc), ytr, lr=0.1, epochs=400)                       # Task 4
    means, stds = sc
    w_real = [wj / s for wj, s in zip(w, stds)]
    b_real = b - sum(wj * m / s for wj, m, s in zip(w, means, stds))
    pred = M.predict_linear(M.apply_scaler(Xte, sc), w, b)
    rmse, r2 = math.sqrt(M.mse(pred, yte)), M.r2_score(pred, yte)                               # Task 5
    job = [1.2, 12.0, 0.0]
    p_job = M.predict_linear(M.apply_scaler([job], sc), w, b)[0]
    f = Figure("Battery model on held-out data: predicted vs measured power", "measured power (W)",
               "predicted power (W)", height=360)
    f.scatter(yte, pred, label="test examples", color="#1d5bbd", r=2.5)
    lo, hi = min(yte), max(yte)
    f.line([lo, hi], [lo, hi], label="perfect prediction", color="#7d756c", dash="5 4")
    rows.append(["Battery model: test RMSE / R²", "%.2f W / %.3f" % (rmse, r2)])
    rows.append(["Battery model: power = a·speed + b·payload + c·slope + d",
                 "a %.1f, b %.2f, c %.2f, d %.1f" % (w_real[0], w_real[1], w_real[2], b_real)])
    rows.append(["12 kg at 1.2 m/s on the flat: power / %d Wh battery lasts" % BATTERY_WH,
                 "%.1f W / %.1f h" % (p_job, BATTERY_WH / p_job)])
    notes.append("The battery model's true relationship includes an extra drain for heavy loads going uphill, "
                 "which a linear model cannot represent; that is part of why the test RMSE is above the 2.5 W "
                 "sensor noise.")
    return [f]


def wet_part(M, rows, notes):
    X, y = wet_floor(2000, seed=3)
    Xtr, Xrest, ytr, yrest = M.train_test_split(X, y, 0.4, random.Random(3))
    Xva, Xte, yva, yte = M.train_test_split(Xrest, yrest, 0.5, random.Random(4))
    w, b = M.fit_logistic(Xtr, ytr, lr=0.5, epochs=400)                                          # Task 6
    pva, pte = M.predict_proba(Xva, w, b), M.predict_proba(Xte, w, b)
    ts = [k / 100 for k in range(2, 96, 2)]
    prec, rec = [], []
    chosen = None
    for t in ts:
        tp, fp, fn, tn = M.confusion_matrix(yva, [1 if p >= t else 0 for p in pva])            # Task 7
        p_, r_, _ = M.precision_recall_f1(tp, fp, fn)
        prec.append(p_)
        rec.append(r_)
        if r_ >= 0.9:
            chosen = t                                    # the largest threshold that still reaches 90% recall
    f = Figure("Wet-floor detector on validation data: choosing the threshold", "threshold", "value", height=320,
               ylim=(0, 1.02))
    f.line(ts, prec, label="precision", color="#1d5bbd")
    f.line(ts, rec, label="recall", color="#ff5a1f")
    f.hline(0.9, label="recall target 0.9")
    if chosen is not None:
        f.vline(chosen, label="chosen threshold %.2f" % chosen, color="#12804a")
    t = chosen if chosen is not None else 0.5
    tp, fp, fn, tn = M.confusion_matrix(yte, [1 if p >= t else 0 for p in pte])
    p_, r_, f1 = M.precision_recall_f1(tp, fp, fn)
    acc = (tp + tn) / len(yte)
    base = sum(1 for v in yte if v == 0) / len(yte)
    rows.append(["Wet floor, threshold %.2f chosen on validation: test precision / recall / F1" % t,
                 "%.2f / %.2f / %.2f" % (p_, r_, f1)])
    rows.append(["Wet floor: test accuracy (always-'dry' would score)", "%.2f (%.2f)" % (acc, base)])
    notes.append("Wet-floor test confusion matrix: TP %d, FP %d, FN %d, TN %d. The validation set holds only %d wet "
                 "patches, so a threshold tuned on it for 90%% recall can land a little above or below 90%% on the "
                 "test set: small validation sets give noisy choices." % (tp, fp, fn, tn, sum(yva)))
    return [f]


def ir_part(M, rows, notes):
    Xp, yp = ir_sensor(60, seed=4)
    Xt, yt = ir_sensor(300, seed=40)

    def u(X):
        return [[(x[0] - 0.8) / 0.7] for x in X]          # distance rescaled to about [-1, 1]

    def make_fit(degree, l2):
        def fit(X, y):
            return M.fit_linear(M.polynomial_features(u(X), degree), y, lr=0.3, epochs=1500, l2=l2)   # Tasks 4, 9
        return fit

    def scorer(degree):
        def score(model, X, y):
            return M.mse(M.predict_linear(M.polynomial_features(u(X), degree), *model), y)
        return score

    results = {}
    for degree in range(1, 7):
        for l2 in (0.0, 0.03):
            results[(degree, l2)] = M.cross_validate(make_fit(degree, l2), scorer(degree), Xp, yp, k=5)   # Task 8
    best = min(results, key=results.get)
    model = make_fit(*best)(Xp, yp)
    test = M.mse(M.predict_linear(M.polynomial_features(u(Xt), best[0]), *model), yt)
    f1 = Figure("Cross-validation error by polynomial degree", "degree", "5-fold CV MSE (V²)", height=300)
    for l2, col in ((0.0, "#ff5a1f"), (0.03, "#1d5bbd")):
        f1.line(list(range(1, 7)), [results[(d, l2)] for d in range(1, 7)], label="L2 = %g" % l2, color=col)
    f2 = Figure("Infrared sensor calibration: degree %d, L2 = %g" % best, "distance (m)", "voltage (V)", height=340)
    f2.scatter([x[0] for x in Xp], yp, label="60 calibration measurements", color="#d9d1c6", r=3)
    ds = [0.1 + 1.4 * k / 200 for k in range(201)]
    f2.line(ds, [ir_true_voltage(d) for d in ds], label="true sensor response", color="#17140f", dash="5 4")
    f2.line(ds, M.predict_linear(M.polynomial_features(u([[d] for d in ds]), best[0]), *model),
            label="fitted curve", color="#ff5a1f")
    rows.append(["IR calibration: chosen degree, L2 / CV MSE", "%d, %g / %.4f" % (best[0], best[1], results[best])])
    rows.append(["IR calibration: one final test MSE (noise floor 0.0144)", "%.4f" % test])
    return [f1, f2]


def main():
    import ml as M
    OUT.mkdir(exist_ok=True)
    rows, notes = [["Result", "Value"]], ["Computed with ml.py (%s)." % ("the reference solution" if SOLUTION else "your code")]
    figs = terrain_part(M, rows, notes) + battery_part(M, rows, notes) + wet_part(M, rows, notes) + ir_part(M, rows, notes)
    notes.append("Every score in the table comes from data the model never trained on. Thresholds, the polynomial "
                 "degree and the regularization strength were chosen on validation data or by cross-validation, "
                 "and each test set was used once.")
    path = save_html(OUT / "ml_report.html", figs, title="Machine learning on robot sensor data", notes=notes,
                     table=rows, open_browser="--open" in sys.argv)
    print("Report written to: %s" % path)


if __name__ == "__main__":
    try:
        main()
    except NotImplementedError as e:
        print("Not yet! The demo needs every task finished. The first unfinished one it reached: %s" % e)
        print("Run 'python3 check.py p09' to see progress, or add --solution to see the finished report.")
        sys.exit(1)
