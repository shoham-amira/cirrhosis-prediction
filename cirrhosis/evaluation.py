"""Performance metrics, bootstrap confidence intervals and calibration."""

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    average_precision_score,
    brier_score_loss,
    confusion_matrix,
    f1_score,
    roc_auc_score,
    roc_curve,
)

from cirrhosis import config


def youden_threshold(y, probability):
    """Threshold maximising sensitivity + specificity - 1."""
    fpr, tpr, thresholds = roc_curve(y, probability)
    return float(thresholds[np.argmax(tpr - fpr)])


def sensitivity_specificity(y, predicted):
    tn, fp, fn, tp = confusion_matrix(y, predicted, labels=[0, 1]).ravel()
    return tp / (tp + fn), tn / (tn + fp)


def metrics(y, probability, threshold):
    """Discrimination, thresholded and overall-accuracy metrics."""
    predicted = (probability >= threshold).astype(int)
    sensitivity, specificity = sensitivity_specificity(y, predicted)
    return {
        "roc_auc": roc_auc_score(y, probability),
        "average_precision": average_precision_score(y, probability),
        "sensitivity": sensitivity,
        "specificity": specificity,
        "f1": f1_score(y, predicted, zero_division=0),
        "brier": brier_score_loss(y, probability),
    }


def calibration_slope_intercept(y, probability):
    """Logistic recalibration: ideal slope is 1 and ideal intercept is 0.

    The intercept is calibration-in-the-large, estimated with the slope fixed
    at 1; a negative value means that risks are overestimated on average.
    """
    p = np.clip(np.asarray(probability, dtype=float), 1e-6, 1 - 1e-6)
    logit = np.log(p / (1 - p))
    slope = LogisticRegression(penalty=None).fit(logit.reshape(-1, 1), y).coef_[0, 0]
    intercept = 0.0
    for _ in range(50):  # Newton steps for an intercept-only model with an offset
        q = 1 / (1 + np.exp(-(logit + intercept)))
        intercept += np.sum(np.asarray(y) - q) / np.sum(q * (1 - q))
    return {"calibration_slope": slope, "calibration_intercept": intercept}


def bootstrap_indices(y, n_bootstrap=config.N_BOOTSTRAP, seed=config.SEED):
    """Patient resamples, stratified so that every one contains both classes."""
    rng = np.random.default_rng(seed)
    groups = [np.flatnonzero(np.asarray(y) == label) for label in (0, 1)]
    return [
        np.concatenate([rng.choice(g, size=len(g), replace=True) for g in groups])
        for _ in range(n_bootstrap)
    ]


def bootstrap_ci(y, probability, threshold, indices):
    """Percentile 95% confidence intervals for every metric."""
    y, probability = np.asarray(y), np.asarray(probability)
    draws = pd.DataFrame([metrics(y[i], probability[i], threshold) for i in indices])
    return draws.quantile([0.025, 0.975])


def bootstrap_auc_difference(y, probability_a, probability_b, indices):
    """Paired difference in ROC-AUC (a - b) with a 95% percentile interval."""
    y, a, b = map(np.asarray, (y, probability_a, probability_b))
    draws = [roc_auc_score(y[i], a[i]) - roc_auc_score(y[i], b[i]) for i in indices]
    low, high = np.percentile(draws, [2.5, 97.5])
    return roc_auc_score(y, a) - roc_auc_score(y, b), low, high
