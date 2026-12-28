"""Training-data experiments that justify the preprocessing and target choices."""

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import cross_val_score

from cirrhosis import config
from cirrhosis.data import make_target
from cirrhosis.models import corrected_standard_error, make_cv, make_pipeline

BASE = config.BASELINE_FEATURES
ABLATIONS = {
    "Reference (baseline features, median imputation)": (BASE, {}),
    "Imputation: median + missing indicators": (BASE, {"imputation": "median_indicator"}),
    "Imputation: multivariable KNN": (BASE, {"imputation": "knn"}),
    "Imputation: iterative regression": (BASE, {"imputation": "iterative"}),
    "Outliers: clipped to IQR fences": (BASE, {"outliers": "clip"}),
    "Outliers: deleted beyond IQR fences": (BASE, {"outliers": "missing"}),
    "Features: without Stage": ([c for c in BASE if c != "Stage"], {}),
    "Features: + Prothrombin/Albumin ratio": (BASE + ["Prothrombin_Albumin_Ratio"], {}),
    "Features: + Fluid_Overload": (BASE + ["Fluid_Overload"], {}),
    "Leakage demonstration: + N_Days": (BASE + ["N_Days"], {}),
}
TARGET_DEFINITIONS = {
    "death_excluding_transplant": "Death vs censored, transplants excluded (primary)",
    "death_transplant_as_alive": "Death vs all others, transplants counted as non-deaths",
    "death_or_transplant": "Death or transplant vs censored",
    "death_within_3_years": "Death within 3 years, unknown 3-year status excluded",
}


def reference_models():
    """Fixed, untuned models: ablations should isolate the preprocessing change."""
    return {
        "Logistic Regression": LogisticRegression(C=0.1, max_iter=2000),
        "Random Forest": RandomForestClassifier(
            n_estimators=200, min_samples_leaf=5, random_state=config.SEED
        ),
    }


def _cv_auc(estimator, X, y, features, preprocessing, n_jobs):
    pipeline = make_pipeline(estimator, features, **preprocessing)
    return cross_val_score(
        pipeline, X[features], y, scoring="roc_auc", cv=make_cv(), n_jobs=n_jobs
    )


def run_ablations(X, y, n_jobs=1):
    """Compare each variant with the reference on identical folds."""
    rows = []
    for model_name, estimator in reference_models().items():
        reference = None
        for label, (features, preprocessing) in ABLATIONS.items():
            scores = _cv_auc(estimator, X, y, features, preprocessing, n_jobs)
            reference = scores if reference is None else reference
            difference = scores - reference
            rows.append(
                {
                    "model": model_name,
                    "variant": label,
                    "cv_roc_auc": scores.mean(),
                    "difference": difference.mean(),
                    "difference_se": corrected_standard_error(difference),
                }
            )
    return pd.DataFrame(rows)


def run_target_sensitivity(df, held_out_index, n_jobs=1):
    """Repeat cross-validation under other outcome definitions.

    Held-out test patients never take part, whatever the definition.
    """
    rows = []
    for definition, label in TARGET_DEFINITIONS.items():
        y = make_target(df, definition)
        y = y[~y.index.isin(held_out_index)]
        for model_name, estimator in reference_models().items():
            scores = _cv_auc(estimator, df.loc[y.index], y, BASE, {}, n_jobs)
            rows.append(
                {
                    "definition": label,
                    "patients": len(y),
                    "events": int(y.sum()),
                    "model": model_name,
                    "cv_roc_auc": scores.mean(),
                    "se": corrected_standard_error(scores),
                }
            )
    return pd.DataFrame(rows)
