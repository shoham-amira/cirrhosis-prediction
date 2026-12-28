"""Candidate classifiers, hyperparameter grids and model selection."""

import numpy as np
from sklearn.calibration import CalibratedClassifierCV
from sklearn.ensemble import (
    AdaBoostClassifier,
    GradientBoostingClassifier,
    RandomForestClassifier,
)
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, RepeatedStratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.svm import SVC
from sklearn.tree import DecisionTreeClassifier

from cirrhosis import config
from cirrhosis.preprocessing import make_preprocessor


def make_cv():
    """The one set of splits shared by every model and every ablation."""
    return RepeatedStratifiedKFold(
        n_splits=config.CV_FOLDS, n_repeats=config.CV_REPEATS, random_state=config.SEED
    )


def candidate_models():
    """Return ``{name: (estimator, grid)}`` ordered from simplest to most complex."""
    seed = config.SEED
    # Platt scaling is fitted on out-of-fold SVM scores.
    svm = SVC()
    return {
        "Logistic Regression": (
            # saga supports L1 and L2 and, unlike liblinear, leaves the intercept
            # unpenalised, so strong regularisation does not distort average risk.
            LogisticRegression(solver="saga", max_iter=5000, random_state=seed),
            {"model__penalty": ["l1", "l2"], "model__C": [0.003, 0.01, 0.03, 0.1, 0.3, 1, 10]},
        ),
        "Decision Tree": (
            DecisionTreeClassifier(random_state=seed),
            {"model__max_depth": [2, 3, 4, None], "model__min_samples_leaf": [1, 10, 20]},
        ),
        "SVM": (
            svm,
            {
                "estimator__model__C": [0.1, 1, 10],
                "estimator__model__gamma": ["scale", 0.01, 0.003],
            },
        ),
        "Random Forest": (
            RandomForestClassifier(n_estimators=200, random_state=seed),
            {"model__min_samples_leaf": [1, 5, 10], "model__max_features": ["sqrt", 0.5]},
        ),
        "AdaBoost": (
            AdaBoostClassifier(random_state=seed),
            {"model__n_estimators": [50, 150], "model__learning_rate": [0.05, 0.2, 1.0]},
        ),
        "Gradient Boosting": (
            GradientBoostingClassifier(subsample=0.8, random_state=seed),
            {
                "model__n_estimators": [50, 150],
                "model__learning_rate": [0.03, 0.1],
                "model__max_depth": [1, 3],
            },
        ),
    }


def make_pipeline(estimator, features, **preprocessing):

    pipeline = Pipeline([
        ("preprocess", make_preprocessor(
            features, **preprocessing
        )),
        ("model", estimator)
    ])

    if isinstance(estimator, SVC):
        return CalibratedClassifierCV(
            estimator=pipeline,
            method="sigmoid",
            cv=5,
            ensemble=False
        )

    return pipeline


def tune(name, X, y, features, n_jobs=1, **preprocessing):
    """Grid-search one candidate on training data.

    Hyperparameters minimise log-loss, a proper scoring rule that rewards
    calibrated risks. ROC-AUC sees only the ranking and is recorded for the
    comparison between model families.
    """
    estimator, grid = candidate_models()[name]
    search = GridSearchCV(
        make_pipeline(estimator, features, **preprocessing),
        grid,
        scoring={"roc_auc": "roc_auc", "log_loss": "neg_log_loss"},
        refit="log_loss",
        cv=make_cv(),
        n_jobs=n_jobs,
        return_train_score=True,
    )
    return search.fit(X, y)


def fold_scores(search):
    """Validation ROC-AUC of the best configuration on each shared fold."""
    n_folds = config.CV_FOLDS * config.CV_REPEATS
    return np.array(
        [search.cv_results_[f"split{i}_test_roc_auc"][search.best_index_] for i in range(n_folds)]
    )


def corrected_standard_error(values):
    """Nadeau-Bengio standard error for repeated k-fold estimates.

    Folds share training patients, so the naive s / sqrt(n) is too small.
    """
    values = np.asarray(values)
    test_train_ratio = 1 / (config.CV_FOLDS - 1)
    return np.sqrt(np.var(values, ddof=1) * (1 / len(values) + test_train_ratio))


def select_model(scores_by_model):
    """One-standard-error rule on cross-validated ROC-AUC.

    Return the simplest model whose mean is within one standard error of the
    best mean. ``scores_by_model`` must be ordered from simplest to most complex.
    """
    means = {name: np.mean(scores) for name, scores in scores_by_model.items()}
    best = max(means, key=means.get)
    cutoff = means[best] - corrected_standard_error(scores_by_model[best])
    return next(name for name, mean in means.items() if mean >= cutoff)
