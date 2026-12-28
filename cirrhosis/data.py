"""Download, verify and load the dataset, and define the prediction targets."""

import hashlib
import urllib.request
from pathlib import Path

import pandas as pd

from cirrhosis import config

BINARY_CODES = {
    "Sex": {"F": 0, "M": 1},
    "Ascites": {"N": 0, "Y": 1},
    "Hepatomegaly": {"N": 0, "Y": 1},
    "Spiders": {"N": 0, "Y": 1},
}
# Coding used by the Mayo Clinic investigators: S = oedema without diuretics,
# or resolved by diuretics; Y = oedema despite diuretics.
EDEMA_CODES = {"N": 0.0, "S": 0.5, "Y": 1.0}


def download(path=config.DEFAULT_DATA_PATH):
    path = Path(path)

    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)

        with urllib.request.urlopen(
            config.DATA_URL, timeout=60
        ) as response:
            content = response.read()

        _verify(content)
        path.write_bytes(content)

    else:
        content = path.read_bytes()
        _verify(content)

    return path


def _verify(content):
    digest = hashlib.sha256(content).hexdigest()
    if digest != config.DATA_SHA256:
        raise ValueError(
            f"Unexpected dataset checksum {digest}; expected {config.DATA_SHA256}."
        )


def load(path=config.DEFAULT_DATA_PATH):
    """Load the data with missing values parsed and categories coded as numbers.

    The UCI file contains the malformed token ``NaNN`` for some missing values.
    Unless it is declared, pandas reads four laboratory columns as text.
    """
    df = pd.read_csv(path, na_values=["NaNN"])
    df["Age"] = df["Age"] / config.DAYS_PER_YEAR
    for column, codes in {**BINARY_CODES, "Edema": EDEMA_CODES}.items():
        coded = df[column].map(codes)
        if (coded.isna() & df[column].notna()).any():
            raise ValueError(f"Unexpected category in column {column}")
        df[column] = coded.astype(float)
    return df


def make_target(df, definition="death_excluding_transplant"):
    """Return a 0/1 target indexed by the patients eligible for a definition.

    ``C`` is censored (alive at last contact), ``CL`` is censored at liver
    transplantation and ``D`` is death.

    death_excluding_transplant  D vs C; CL removed (the original question)
    death_transplant_as_alive   D vs C or CL
    death_or_transplant         D or CL vs C
    death_within_3_years        death by 3 years vs known alive at 3 years;
                                patients censored or transplanted earlier have
                                an unknown outcome and are removed
    """
    status = df["Status"]
    if definition == "death_excluding_transplant":
        eligible = status != "CL"
        target = status == "D"
    elif definition == "death_transplant_as_alive":
        eligible = status.notna()
        target = status == "D"
    elif definition == "death_or_transplant":
        eligible = status.notna()
        target = status.isin(["D", "CL"])
    elif definition == "death_within_3_years":
        horizon = 3 * config.DAYS_PER_YEAR
        target = (status == "D") & (df["N_Days"] <= horizon)
        eligible = target | (df["N_Days"] > horizon)
    else:
        raise ValueError(f"Unknown target definition: {definition}")
    return target[eligible].astype(int).rename("target")
