"""Row-wise engineered features. Nothing here is estimated from the data."""

import numpy as np


def fluid_overload(ascites, edema):
    """Ascites together with any oedema (coded 0, 0.5 or 1).

    A missing component gives a missing result unless the other component is
    absent, in which case the conjunction is known to be false.
    """
    both = ((ascites == 1) & (edema > 0)).astype(float)
    known = (ascites == 0) | (edema == 0) | (ascites.notna() & edema.notna())
    return both.where(known, np.nan)


def add_engineered_features(df):
    """Return a copy of ``df`` with the engineered features added.

    INR is not derived from Prothrombin. It is defined as
    (patient PT / mean normal PT) ** ISI, and neither the laboratory reference
    time nor the reagent sensitivity index (ISI) was recorded.
    """
    df = df.copy()
    df["Prothrombin_Albumin_Ratio"] = df["Prothrombin"] / df["Albumin"]
    df["Fluid_Overload"] = fluid_overload(df["Ascites"], df["Edema"])
    return df
