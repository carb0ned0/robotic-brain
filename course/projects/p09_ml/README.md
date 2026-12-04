# Project 9: Machine learning on robot data

You will write a small machine learning toolkit from scratch (data splitting, feature scaling, k-nearest neighbours, linear and logistic regression trained by gradient descent, evaluation metrics, cross-validation and polynomial features) and use it on four simulated robot datasets. Nothing is imported except the Python standard library, so every number in the final report comes from code you wrote. Each task matches a lesson in Module 9.

**File you edit:** `ml.py` (Tasks 1–9).
**Files you can read but should not edit:** `tests/`, `solution/`, `demo.py`, and `../robolib/data.py`, which generates the datasets.

## How to work

1. From the `projects` folder, run `python3 check.py p09`. Every task fails at first. That is expected.
2. Read the next docstring, replace the `raise NotImplementedError(...)` line with your code, and run the check again. Add `-v` for details.
3. Look at the data: `from robolib.data import terrain` then `X, y = terrain(); print(X[:5], y[:5])`.
4. Stuck for more than 20 minutes? Re-read the lesson section, then peek at `solution/`.

## Tasks

| Task | Lesson | What you write |
|---|---|---|
| 1 | 1 | `train_test_split`: shuffle and hold out a test set |
| 2 | 1 | `fit_scaler` and `apply_scaler`: standardization |
| 3 | 1 | `knn_predict`: k-nearest neighbours with tie-breaking |
| 4 | 2 | `predict_linear` and `fit_linear`: gradient descent, with optional L2 |
| 5 | 2 | `mse` and `r2_score` |
| 6 | 3 | `predict_proba` and `fit_logistic`: logistic regression |
| 7 | 3 | `confusion_matrix` and `precision_recall_f1` |
| 8 | 4 | `kfold_indices` and `cross_validate` |
| 9 | 4 | `polynomial_features` |

## The demo

When all nine tasks pass, run:

```console
python3 p09_ml/demo.py --open
```

The report in `p09_ml/out/ml_report.html` covers:

1. **Terrain recognition** with k-NN, before and after scaling, with the test confusion matrix and a chart of the features.
2. **A battery-drain model** fitted to a fleet log, its held-out RMSE and R², the learned watts per m/s, per kg and per % of slope, and how long a 400 Wh battery lasts on a typical job.
3. **A wet-floor detector** whose threshold is chosen on validation data to reach 90% recall, then scored once on the test set.
4. **An infrared range-sensor calibration curve**, with polynomial degree and regularization chosen by 5-fold cross-validation.

Add `--solution` to see the finished report.

## Stretch goals

- **Mini-batch SGD.** Add a `batch_size` argument to `fit_linear` and shuffle every epoch. Compare the loss curves for batch sizes 1, 16 and full batch.
- **Softmax regression.** Write a multi-class version of `fit_logistic` and use it for the three terrains. Compare it with k-NN.
- **ROC and AUC.** Sweep the wet-floor threshold, plot the ROC curve, and compute the area under it.
- **Interaction features.** The battery data contains an uphill-with-load effect. Add a `payload × max(slope, 0)` feature and see how much the RMSE falls.
- **Leakage on purpose.** Fit the scaler on all the data before splitting and compare the scores. Then think about where leakage hides in real robot logs.

## Portfolio angle

This project shows that you understand what libraries such as scikit-learn do inside. Put the report in your portfolio with a short write-up of one decision, for example how you chose the wet-floor threshold and why accuracy would have been misleading. A fair résumé line: "Implemented k-NN, linear and logistic regression, cross-validation and evaluation metrics from scratch in Python; built a battery-drain model (R² 0.95 on held-out data) and a wet-floor detector tuned for high recall from simulated robot sensor logs."
