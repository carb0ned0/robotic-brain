"""Project 9: a small machine learning toolkit, from scratch (Tasks 1 to 9).

Fill in each function. Delete the `raise NotImplementedError(...)` line and write
your code in its place. Check your work from the projects folder with:

    python3 check.py p09

Conventions: X is a list of feature rows (each a list of floats) and y is a list of
labels, one per row. Weights w are a list with one number per feature; b is the bias.
Functions return NEW lists and never change their inputs.
"""
import math
import random
from collections import Counter


# ---------------------------------------------------------------- lesson 1: data and k-NN

def train_test_split(X, y, test_fraction=0.25, rng=random):
    """Task 1 (lesson 1). Shuffle and split a dataset. Return (X_train, X_test, y_train, y_test).

    Make order = list(range(n)), shuffle it with rng.shuffle(order), and put the first
    n_test = round(n * test_fraction) indices in the TEST set and the rest in the
    training set, keeping each row with its label. Raise ValueError if len(X) != len(y).
    """
    raise NotImplementedError("Task 1: train_test_split")


def fit_scaler(X):
    """Task 2 (lesson 1), part 1. Return (means, stds): each feature's mean and population
    standard deviation (divide by n). If a feature's std is 0, use 1.0 instead, so that
    scaling never divides by zero.

    fit_scaler([[1, 10], [3, 10]])  -> ([2.0, 10.0], [1.0, 1.0])
    """
    raise NotImplementedError("Task 2: fit_scaler")


def apply_scaler(X, scaler):
    """Task 2 (lesson 1), part 2. Standardize rows with a (means, stds) pair from fit_scaler:
    each value becomes (value - mean) / std. Return new rows.
    """
    raise NotImplementedError("Task 2: apply_scaler")


def knn_predict(X_train, y_train, x, k=5):
    """Task 3 (lesson 1). Predict the label of x by majority vote of its k nearest training
    rows (Euclidean distance). If two or more labels tie for the most votes, return the
    tied label whose closest member is nearest to x. If k > len(X_train), use them all.
    """
    raise NotImplementedError("Task 3: knn_predict")


# ---------------------------------------------------------------- lesson 2: linear regression

def predict_linear(X, w, b):
    """Task 4 (lesson 2), part 1. Return [w . x + b for each row x]."""
    raise NotImplementedError("Task 4: predict_linear")


def fit_linear(X, y, lr=0.1, epochs=500, l2=0.0):
    """Task 4 (lesson 2), part 2. Linear regression by full-batch gradient descent.

    Start from w = 0 and b = 0. Each epoch, with errors e_i = (w . x_i + b) - y_i:
        w_j <- w_j - lr * ( (2/N) * sum_i e_i * x_ij  +  2 * l2 * w_j )
        b   <- b   - lr * ( (2/N) * sum_i e_i )
    (the l2 term is the gradient of the L2 penalty l2 * sum_j w_j^2; the bias is not
    penalised). Compute all the gradients from the same errors before updating.
    Return (w, b). Scale your features first, or use a small lr.
    """
    raise NotImplementedError("Task 4: fit_linear")


def mse(pred, y):
    """Task 5 (lesson 2), part 1. Mean squared error between predictions and labels."""
    raise NotImplementedError("Task 5: mse")


def r2_score(pred, y):
    """Task 5 (lesson 2), part 2. R^2 = 1 - MSE / Var(y), with Var the population variance.
    If Var(y) is 0, return 1.0 when the predictions are perfect and 0.0 otherwise.

    r2_score([1, 2, 3], [1, 2, 3]) -> 1.0;  r2_score([2, 2, 2], [1, 2, 3]) -> 0.0
    """
    raise NotImplementedError("Task 5: r2_score")


# ---------------------------------------------------------------- lesson 3: classification

def sigmoid(z):
    """1 / (1 + e^-z), computed without overflow. Provided, not a task."""
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    e = math.exp(z)
    return e / (1.0 + e)


def predict_proba(X, w, b):
    """Task 6 (lesson 3), part 1. Return [sigmoid(w . x + b) for each row x]."""
    raise NotImplementedError("Task 6: predict_proba")


def fit_logistic(X, y, lr=0.5, epochs=500, l2=0.0):
    """Task 6 (lesson 3), part 2. Logistic regression by full-batch gradient descent on
    the binary cross-entropy. Labels are 0 or 1. Start from w = 0, b = 0. Each epoch,
    with e_i = sigmoid(w . x_i + b) - y_i:
        w_j <- w_j - lr * ( (1/N) * sum_i e_i * x_ij  +  2 * l2 * w_j )
        b   <- b   - lr * ( (1/N) * sum_i e_i )
    Return (w, b).
    """
    raise NotImplementedError("Task 6: fit_logistic")


def confusion_matrix(y_true, y_pred):
    """Task 7 (lesson 3), part 1. For 0/1 labels, return (tp, fp, fn, tn).

    confusion_matrix([1, 1, 0, 0, 1], [1, 0, 1, 0, 1]) -> (2, 1, 1, 1)
    """
    raise NotImplementedError("Task 7: confusion_matrix")


def precision_recall_f1(tp, fp, fn):
    """Task 7 (lesson 3), part 2. Return (precision, recall, f1).
    precision = tp / (tp + fp), recall = tp / (tp + fn), f1 = 2 p r / (p + r).
    Any of them whose denominator is 0 is 0.0.

    precision_recall_f1(24, 16, 6) -> (0.6, 0.8, 0.6857...)
    """
    raise NotImplementedError("Task 7: precision_recall_f1")


# ---------------------------------------------------------------- lesson 4: generalization

def kfold_indices(n, k=5):
    """Task 8 (lesson 4), part 1. Split indices 0..n-1 into k folds, where fold i holds
    i, i + k, i + 2k, ... Return a list of k pairs (train_indices, val_indices): for
    pair i, val_indices is fold i and train_indices is every other index, in increasing
    order. Raise ValueError if k < 2 or k > n.

    kfold_indices(5, 2) -> [([1, 3], [0, 2, 4]), ([0, 2, 4], [1, 3])]
    """
    raise NotImplementedError("Task 8: kfold_indices")


def cross_validate(fit, score, X, y, k=5):
    """Task 8 (lesson 4), part 2. k-fold cross-validation.

    fit(X_train, y_train) returns a model; score(model, X_val, y_val) returns a number.
    Use kfold_indices(len(X), k); for each pair fit on the training rows and score on
    the validation rows. Return the mean of the k scores.
    """
    raise NotImplementedError("Task 8: cross_validate")


def polynomial_features(X, degree):
    """Task 9 (lesson 4). For rows with ONE feature x, return rows [x, x^2, ..., x^degree]
    (no constant term: the bias b plays that role). Raise ValueError if degree < 1.

    polynomial_features([[2.0], [3.0]], 3) -> [[2.0, 4.0, 8.0], [3.0, 9.0, 27.0]]
    """
    raise NotImplementedError("Task 9: polynomial_features")
