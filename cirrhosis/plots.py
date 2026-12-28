"""Figures for the README and the report."""

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from sklearn.metrics import confusion_matrix, precision_recall_curve, roc_curve

BLUE, ORANGE, GRAY, INK, MUTED = "#257de0", "#f47230", "#bdbdbd", "#191919", "#666666"

plt.rcParams.update(
    {
        "font.size": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.edgecolor": "#bdbdbd",
        "axes.labelcolor": INK,
        "axes.titlesize": 11,
        "axes.titlelocation": "left",
        "xtick.color": MUTED,
        "ytick.color": MUTED,
        "legend.frameon": False,
        "savefig.dpi": 160,
        "savefig.bbox": "tight",
    }
)


def _save(figure, path):
    figure.savefig(path)
    plt.close(figure)


def model_comparison(table, path):
    """Cross-validated and held-out ROC-AUC with intervals for every model."""
    table = table.sort_values("cv_roc_auc")
    positions = np.arange(len(table))
    figure, axis = plt.subplots(figsize=(7.5, 3.8))
    axis.errorbar(
        table["cv_roc_auc"], positions + 0.13, xerr=table["cv_se"],
        fmt="o", ms=7, lw=1.8, color=BLUE, label="Cross-validation, training set (±1 SE)",
    )
    axis.errorbar(
        table["roc_auc"], positions - 0.13,
        xerr=[table["roc_auc"] - table["roc_auc_low"], table["roc_auc_high"] - table["roc_auc"]],
        fmt="s", ms=7, lw=1.8, color=ORANGE, label="Held-out test set (95% CI)",
    )
    axis.set_yticks(positions, table["model"], color=INK)
    axis.set_xlabel("ROC-AUC")
    axis.grid(axis="x", color="#ececec", lw=0.8)
    axis.set_axisbelow(True)
    axis.legend(loc="lower center", bbox_to_anchor=(0.45, 1.0), ncol=2)
    _save(figure, path)


def roc_pr_curves(y, probabilities, selected, path):
    """ROC and precision-recall curves, with the selected model emphasised."""
    figure, (roc, pr) = plt.subplots(1, 2, figsize=(9, 4.2))
    others_labelled = False
    for name in sorted(probabilities, key=lambda n: n == selected):
        chosen = name == selected
        label = selected if chosen else (None if others_labelled else "Other five models")
        others_labelled = others_labelled or not chosen
        style = {"color": BLUE if chosen else GRAY, "lw": 2.2 if chosen else 1.1, "label": label}
        fpr, tpr, _ = roc_curve(y, probabilities[name])
        precision, recall, _ = precision_recall_curve(y, probabilities[name])
        roc.plot(fpr, tpr, **style)
        pr.plot(recall, precision, **style)
    roc.plot([0, 1], [0, 1], color=MUTED, lw=1, ls=":")
    pr.axhline(np.mean(y), color=MUTED, lw=1, ls=":")
    pr.text(0.01, np.mean(y) + 0.015, f"Prevalence {np.mean(y):.2f}", color=MUTED, fontsize=9)
    roc.set(xlabel="1 - specificity", ylabel="Sensitivity", title="ROC curve")
    pr.set(xlabel="Recall (sensitivity)", ylabel="Precision", title="Precision-recall curve",
           ylim=(0, 1.03))
    roc.legend(loc="lower right")
    figure.tight_layout()
    _save(figure, path)


def calibration(y, probability, model_name, path, n_bins=5):
    """Observed event rate against mean predicted risk in equal-sized groups."""
    order = np.argsort(probability)
    groups = np.array_split(order, n_bins)
    y = np.asarray(y)
    predicted = np.array([probability[g].mean() for g in groups])
    observed = np.array([y[g].mean() for g in groups])
    sizes = np.array([len(g) for g in groups])
    z = 1.96  # Wilson intervals
    centre = (observed + z**2 / (2 * sizes)) / (1 + z**2 / sizes)
    half = z * np.sqrt(observed * (1 - observed) / sizes + z**2 / (4 * sizes**2)) / (
        1 + z**2 / sizes
    )
    figure, axis = plt.subplots(figsize=(4.6, 4.4))
    axis.plot([0, 1], [0, 1], color=MUTED, lw=1, ls=":")
    axis.text(0.72, 0.66, "ideal", color=MUTED, fontsize=9)
    axis.errorbar(
        predicted, observed,
        yerr=[np.maximum(observed - (centre - half), 0), np.maximum(centre + half - observed, 0)],
        fmt="o-", ms=7, lw=1.8, color=BLUE,
    )
    axis.set(xlabel="Mean predicted risk", ylabel="Observed proportion of deaths",
             title=f"{model_name}, test set (fifths of risk, 95% CI)",
             xlim=(-0.02, 1.02), ylim=(-0.02, 1.02))
    _save(figure, path)


def confusion_matrices(y, probabilities, thresholds, path):
    """Test-set confusion matrix of every model at its training-derived threshold."""
    figure, axes = plt.subplots(2, 3, figsize=(8.4, 5.6))
    for axis, (name, probability) in zip(axes.flat, probabilities.items()):
        matrix = confusion_matrix(y, probability >= thresholds[name])
        axis.imshow(matrix / matrix.sum(axis=1, keepdims=True), cmap="Blues", vmin=0, vmax=1.3)
        for (row, column), count in np.ndenumerate(matrix):
            axis.text(column, row, count, ha="center", va="center", fontsize=13, color=INK)
        axis.set_xticks([0, 1], ["Alive", "Died"])
        axis.set_yticks([0, 1], ["Alive", "Died"])
        axis.set_title(name)
        axis.spines[:].set_visible(False)
        axis.tick_params(length=0)
    figure.supxlabel("Predicted")
    figure.supylabel("Observed")
    figure.tight_layout()
    _save(figure, path)


def ablations(table, path):
    """Change in cross-validated ROC-AUC against the reference pipeline."""
    variants = [v for v in table["variant"].unique() if not v.startswith("Reference")]
    positions = np.arange(len(variants))[::-1]
    figure, axis = plt.subplots(figsize=(7.5, 4.6))
    axis.axvline(0, color=MUTED, lw=1)
    styles = {"Logistic Regression": (BLUE, "o", 0.14), "Random Forest": (ORANGE, "s", -0.14)}
    for model, (color, marker, offset) in styles.items():
        rows = table[table["model"] == model].set_index("variant").loc[variants]
        axis.errorbar(rows["difference"], positions + offset, xerr=rows["difference_se"],
                      fmt=marker, ms=6, lw=1.6, color=color, label=model)
    axis.set_yticks(positions, variants, color=INK)
    axis.set_xlabel("Change in cross-validated ROC-AUC vs reference (±1 SE)")
    axis.grid(axis="x", color="#ececec", lw=0.8)
    axis.set_axisbelow(True)
    axis.legend(loc="lower center", bbox_to_anchor=(0.4, 1.0), ncol=2)
    _save(figure, path)


def importance(table, model_name, path):
    """Permutation importance of the selected model on training-set folds."""
    table = table.sort_values("importance")
    figure, axis = plt.subplots(figsize=(6.5, 4.8))
    axis.barh(table["feature"], table["importance"], xerr=table["sd"], height=0.6,
              color=BLUE, error_kw={"lw": 1.2, "ecolor": MUTED})
    axis.axvline(0, color=MUTED, lw=1)
    axis.set_xlabel("Drop in ROC-AUC when the feature is shuffled (±1 SD across folds)")
    axis.set_title(model_name)
    axis.tick_params(axis="y", colors=INK, length=0)
    _save(figure, path)
