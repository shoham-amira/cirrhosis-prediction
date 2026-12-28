"""Run the corrected modelling workflow from raw data to tables and figures.

    python run_pipeline.py [--data PATH] [--results DIR] [--jobs N]
"""

import argparse
import json
import os
import time
from pathlib import Path

# Worker processes already run in parallel; stop each one from also starting
# a full set of linear-algebra threads.
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")

import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.inspection import permutation_importance
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split

from cirrhosis import config, data, evaluation, experiments, models, plots
from cirrhosis.features import add_engineered_features


def parse_arguments():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--data", type=Path, default=config.DEFAULT_DATA_PATH,
                        help="dataset CSV; downloaded from UCI if it does not exist")
    parser.add_argument("--results", type=Path, default=config.DEFAULT_RESULTS_DIR)
    parser.add_argument("--jobs", type=int, default=4, help="parallel worker processes")
    return parser.parse_args()


def tune_all(X_train, y_train, jobs):
    """Tune every candidate on the shared folds and apply the selection rule."""
    searches, scores, rows = {}, {}, []
    for name in models.candidate_models():
        search = models.tune(name, X_train, y_train, config.BASELINE_FEATURES, n_jobs=jobs)
        searches[name], scores[name] = search, models.fold_scores(search)
        rows.append(
            {
                "model": name,
                "cv_roc_auc": scores[name].mean(),
                "cv_se": models.corrected_standard_error(scores[name]),
                "train_fold_roc_auc": search.cv_results_["mean_train_roc_auc"][search.best_index_],
                "cv_log_loss": -search.best_score_,
                "best_parameters": json.dumps(
                    {k.split("__")[-1]: v for k, v in search.best_params_.items()}
                ),
            }
        )
        print(f"  {name}: CV ROC-AUC {scores[name].mean():.3f}")
    return searches, pd.DataFrame(rows), models.select_model(scores)


def evaluate_on_test(searches, selected, split, jobs):
    """Fix thresholds on out-of-fold training predictions, then score the test set."""
    X_train, X_test, y_train, y_test = split
    indices = evaluation.bootstrap_indices(y_test)
    folds = StratifiedKFold(config.CV_FOLDS, shuffle=True, random_state=config.SEED)
    rows, probabilities, thresholds = [], {}, {}
    for name, search in searches.items():
        out_of_fold = cross_val_predict(
            clone(search.best_estimator_), X_train, y_train, cv=folds,
            method="predict_proba", n_jobs=jobs,
        )[:, 1]
        thresholds[name] = evaluation.youden_threshold(y_train, out_of_fold)
        probabilities[name] = search.predict_proba(X_test)[:, 1]
        point = evaluation.metrics(y_test, probabilities[name], thresholds[name])
        interval = evaluation.bootstrap_ci(y_test, probabilities[name], thresholds[name], indices)
        row = {"model": name, "threshold": thresholds[name]}
        for metric, value in point.items():
            row[metric] = value
            row[f"{metric}_low"], row[f"{metric}_high"] = interval[metric]
        row.update(evaluation.calibration_slope_intercept(y_test, probabilities[name]))
        rows.append(row)
    for row in rows:
        difference = evaluation.bootstrap_auc_difference(
            y_test, probabilities[row["model"]], probabilities[selected], indices
        )
        row["auc_minus_selected"], row["difference_low"], row["difference_high"] = difference
    return pd.DataFrame(rows), probabilities, thresholds


def feature_importance(estimator, X, y):
    """Permutation importance on validation folds of the training set."""
    folds = StratifiedKFold(config.CV_FOLDS, shuffle=True, random_state=config.SEED)
    drops = []
    for fit_index, validation_index in folds.split(X, y):
        fitted = clone(estimator).fit(X.iloc[fit_index], y.iloc[fit_index])
        result = permutation_importance(
            fitted, X.iloc[validation_index], y.iloc[validation_index],
            scoring="roc_auc", n_repeats=20, random_state=config.SEED,
        )
        drops.append(result.importances_mean)
    return pd.DataFrame(
        {"feature": X.columns, "importance": np.mean(drops, axis=0), "sd": np.std(drops, axis=0, ddof=1)}
    ).sort_values("importance", ascending=False)


def main():
    args = parse_arguments()
    started = time.time()
    tables, figures = args.results / "tables", args.results / "figures"
    tables.mkdir(parents=True, exist_ok=True)
    figures.mkdir(parents=True, exist_ok=True)

    def save(table, name):
        table.to_csv(tables / f"{name}.csv", index=False, float_format="%.4f")

    df = add_engineered_features(data.load(data.download(args.data)))
    y = data.make_target(df)
    train_index, test_index = train_test_split(
        y.index, test_size=config.TEST_SIZE, stratify=y, random_state=config.SEED
    )
    # Fold assignment depends on row order, so keep one canonical order everywhere.
    train_index, test_index = train_index.sort_values(), test_index.sort_values()
    X_train = df.loc[train_index, config.BASELINE_FEATURES]
    X_test = df.loc[test_index, config.BASELINE_FEATURES]
    y_train, y_test = y[train_index], y[test_index]
    print(f"Training: {len(y_train)} patients, {y_train.sum()} deaths. "
          f"Test: {len(y_test)} patients, {y_test.sum()} deaths.")

    print("Ablations and outcome definitions (training patients only)")
    ablation_table = experiments.run_ablations(df.loc[train_index], y_train, args.jobs)
    save(ablation_table, "ablations")
    target_table = experiments.run_target_sensitivity(df, test_index, args.jobs)
    save(target_table, "target_sensitivity")
    # The primary outcome appears in both tables and must agree exactly.
    if not np.isclose(ablation_table["cv_roc_auc"].iloc[0], target_table["cv_roc_auc"].iloc[0]):
        raise RuntimeError("Cross-validation folds differ between experiments")

    print("Tuning")
    searches, cv_table, selected = tune_all(X_train, y_train, args.jobs)
    print(f"Selected by the one-standard-error rule: {selected}")
    save(cv_table, "cross_validation")

    test_table, probabilities, thresholds = evaluate_on_test(
        searches, selected, (X_train, X_test, y_train, y_test), args.jobs
    )
    save(test_table, "test_performance")
    importance_table = feature_importance(searches[selected].best_estimator_, X_train, y_train)
    save(importance_table, "permutation_importance")
    (tables / "run_summary.json").write_text(json.dumps({
        "selected_model": selected,
        "train_patients": len(y_train), "train_deaths": int(y_train.sum()),
        "test_patients": len(y_test), "test_deaths": int(y_test.sum()),
        "seed": config.SEED,
    }, indent=2) + "\n")

    plots.model_comparison(cv_table.merge(test_table, on="model"), figures / "model_comparison.png")
    plots.roc_pr_curves(y_test, probabilities, selected, figures / "roc_pr_curves.png")
    plots.calibration(y_test, probabilities[selected], selected, figures / "calibration.png")
    plots.confusion_matrices(y_test, probabilities, thresholds, figures / "confusion_matrices.png")
    plots.ablations(ablation_table, figures / "ablations.png")
    plots.importance(importance_table, selected, figures / "permutation_importance.png")
    print(test_table[["model", "roc_auc", "roc_auc_low", "roc_auc_high", "average_precision"]]
          .round(3).to_string(index=False))
    print(f"Finished in {(time.time() - started) / 60:.1f} minutes")


if __name__ == "__main__":
    main()
