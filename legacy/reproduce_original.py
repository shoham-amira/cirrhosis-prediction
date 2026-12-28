"""Re-run the original modelling script unchanged, with and without N_Days.

    python legacy/reproduce_original.py {original,without_n_days}

The original file is executed as it was committed. Only Colab magics, the
Sweetviz report and plotting are removed, and the input path is replaced.
Results are written to results/tables/legacy_<variant>.csv.
"""

import contextlib
import io
import re
import sys
import tempfile
import warnings
from pathlib import Path
from unittest.mock import MagicMock

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cirrhosis.data import download  # noqa: E402


class PlotStub(MagicMock):
    """Accepts every plotting call and draws nothing."""

    def subplots(self, *args, **kwargs):
        axes = np.empty(12, dtype=object)
        axes[:] = [MagicMock() for _ in range(12)]
        return MagicMock(), axes


def prepared_source(csv_path, drop_n_days):
    source = (ROOT / "legacy" / "eda_cleaning_modeling.py").read_text(encoding="utf-8")
    source = re.sub(r"^(pip install|!pip).*$", "", source, flags=re.M)
    start, end = source.index("import sweetviz as sv"), source.index("num_vars = [")
    source = source[:start] + source[end:]
    replacements = {
        "import seaborn as sns": "",
        "import matplotlib.pyplot as plt": "",
        "/content/cirrhosis.csv": csv_path.as_posix(),
        "n_jobs=-1": "n_jobs=1",
    }
    if drop_n_days:
        replacements["data.drop('ID', axis=1, inplace=True)"] = (
            "data.drop(['ID', 'N_Days'], axis=1, inplace=True)"
        )
    for old, new in replacements.items():
        if old not in source:
            raise RuntimeError(f"Original script changed; cannot find {old!r}")
        source = source.replace(old, new)
    return source


def main():
    variant = sys.argv[1] if len(sys.argv) > 1 else "original"
    if variant not in ("original", "without_n_days"):
        raise SystemExit(__doc__)
    warnings.filterwarnings("ignore")
    with tempfile.TemporaryDirectory() as folder:
        csv_path = Path(folder) / "cirrhosis.csv"
        pd.read_csv(download(), na_values=["NaNN"]).to_csv(csv_path, index=False)
        namespace = {"sns": PlotStub(), "plt": PlotStub(), "display": lambda *a, **k: None}
        with contextlib.redirect_stdout(io.StringIO()):
            source = prepared_source(csv_path, variant == "without_n_days")
            exec(compile(source, "eda_cleaning_modeling.py", "exec"), namespace)

    table = namespace["res"][["model", "AUC-train", "AUC-test"]].copy()
    table.loc[len(table) + 1] = [
        "Tuned Logistic Regression", namespace["auc_train"], namespace["auc_test"]
    ]
    output = ROOT / "results" / "tables" / f"legacy_{variant}.csv"
    output.parent.mkdir(parents=True, exist_ok=True)
    table.to_csv(output, index=False, float_format="%.4f")
    print(table.round(3).to_string(index=False))
    print("Best parameters:", namespace["best_params"])
    cleaned = namespace["data"]
    blanked = cleaned["Bilirubin"] == 0
    print(f"Bilirubin blanked as outlier and coded 0: {blanked.sum()} patients, "
          f"{cleaned.loc[blanked, 'Status_binary'].mean():.0%} died")
    print(namespace["selection"].loc[["Prothrombin_Albumin_Ratio", "INR", "Fluid_Overload"]])


if __name__ == "__main__":
    main()
