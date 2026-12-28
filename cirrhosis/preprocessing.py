"""Preprocessing that is fitted inside each cross-validation training fold."""

import numpy as np
from sklearn.base import BaseEstimator, TransformerMixin
from sklearn.compose import ColumnTransformer
from sklearn.experimental import enable_iterative_imputer  # noqa: F401
from sklearn.impute import IterativeImputer, KNNImputer, SimpleImputer
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import FunctionTransformer, StandardScaler
from sklearn.utils.validation import check_is_fitted, validate_data

from cirrhosis import config

IMPUTERS = ("median", "median_indicator", "knn", "iterative")


class IQROutlierTreatment(TransformerMixin, BaseEstimator):
    """Clip values beyond the 1.5 x IQR fences, or set them to missing.

    The fences come from the data passed to ``fit``. The main analysis does not
    use this class; it exists to measure what outlier treatment costs.
    """

    def __init__(self, action="clip"):
        self.action = action

    def fit(self, X, y=None):
        X = validate_data(self, X, dtype=float, ensure_all_finite="allow-nan")
        q1, q3 = np.nanpercentile(X, [25, 75], axis=0)
        self.lower_ = q1 - 1.5 * (q3 - q1)
        self.upper_ = q3 + 1.5 * (q3 - q1)
        return self

    def transform(self, X):
        check_is_fitted(self)
        X = validate_data(
            self, X, dtype=float, ensure_all_finite="allow-nan", reset=False
        )
        if self.action == "clip":
            return np.clip(X, self.lower_, self.upper_)
        if self.action == "missing":
            return np.where((X < self.lower_) | (X > self.upper_), np.nan, X)
        raise ValueError(f"Unknown action: {self.action}")

    def get_feature_names_out(self, input_features=None):
        return np.asarray(input_features, dtype=object)


def make_imputer(strategy):
    """Return an imputer that sees all (already standardised) columns at once."""
    if strategy == "median":
        return SimpleImputer(strategy="median")
    if strategy == "median_indicator":
        return SimpleImputer(strategy="median", add_indicator=True)
    if strategy == "knn":
        return KNNImputer(n_neighbors=10, weights="distance")
    if strategy == "iterative":
        return IterativeImputer(max_iter=20, tol=1e-2, random_state=config.SEED)
    raise ValueError(f"Unknown imputation strategy: {strategy}")


def make_preprocessor(features, imputation="median", outliers=None):
    """Build the log-transform, scaling and imputation pipeline.

    Scaling precedes imputation because KNN distances depend on units. It also
    suits the L1/L2 penalties of logistic regression and the SVM kernel; tree
    models are unaffected by it.
    """
    log_columns = [c for c in features if c in config.LOG_SCALE]
    other_numeric = [c for c in features if c in config.NUMERIC and c not in log_columns]
    remaining = [c for c in features if c not in config.NUMERIC]

    def numeric_steps(log):
        steps = []
        if outliers:
            steps.append(("outliers", IQROutlierTreatment(action=outliers)))
        if log:
            steps.append(("log", FunctionTransformer(np.log, feature_names_out="one-to-one")))
        return Pipeline(steps) if steps else "passthrough"

    columns = ColumnTransformer(
        [
            ("log", numeric_steps(log=True), log_columns),
            ("numeric", numeric_steps(log=False), other_numeric),
            ("categorical", "passthrough", remaining),
        ],
        verbose_feature_names_out=False,
    )
    return Pipeline(
        [
            ("columns", columns),
            ("scale", StandardScaler()),
            ("impute", make_imputer(imputation)),
        ]
    )
