"""Tests for data loading, preprocessing, model selection and evaluation."""

import numpy as np
import pandas as pd
import pytest
from sklearn.linear_model import LogisticRegression

from cirrhosis import config, data, evaluation, models
from cirrhosis.features import add_engineered_features, fluid_overload
from cirrhosis.preprocessing import IMPUTERS, IQROutlierTreatment, make_preprocessor

RAW = """ID,N_Days,Status,Drug,Age,Sex,Ascites,Hepatomegaly,Spiders,Edema,Bilirubin,Cholesterol,Albumin,Copper,Alk_Phos,SGOT,Tryglicerides,Platelets,Prothrombin,Stage
1,400,D,D-penicillamine,21464,F,Y,Y,Y,Y,14.5,261,2.6,156,1718,137.95,172,190,12.2,4
2,4500,C,Placebo,20617,M,N,Y,Y,N,1.1,NaNN,4.14,54,7394.8,113.52,88,221,10.6,3
3,900,C,NaNN,20000,F,NaNN,NaNN,NA,S,1.0,NA,3.5,NA,NA,NA,NA,200,10.0,3
4,1000,CL,Placebo,15000,F,N,N,N,N,5.0,300,3.4,100,1500,120,110,250,10.9,4
5,2000,D,Placebo,18000,F,N,N,N,N,3.0,280,3.4,90,1500,120,110,250,11.0,4
"""


@pytest.fixture
def small(tmp_path):
    path = tmp_path / "raw.csv"
    path.write_text(RAW)
    return data.load(path)


@pytest.fixture
def synthetic():
    rng = np.random.default_rng(0)
    n = 120
    X = pd.DataFrame({c: rng.lognormal(1, 0.5, n) for c in config.NUMERIC})
    for column in config.BINARY + config.ORDINAL:
        X[column] = rng.integers(0, 2, n).astype(float)
    y = pd.Series((X["Bilirubin"] + rng.normal(0, 1, n) > 3).astype(int))
    X.loc[:29, ["Cholesterol", "Copper", "Ascites"]] = np.nan
    return X[config.BASELINE_FEATURES], y


def test_malformed_missing_token_is_parsed_as_missing(small):
    assert small["Cholesterol"].dtype == float
    assert small["Cholesterol"].isna().sum() == 2
    assert np.isnan(small.loc[2, "Ascites"])


def test_unexpected_category_is_rejected(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text(RAW.replace("20617,M", "20617,X"))
    with pytest.raises(ValueError, match="Sex"):
        data.load(path)


def test_target_definitions(small):
    assert data.make_target(small).to_dict() == {0: 1, 1: 0, 2: 0, 4: 1}
    assert data.make_target(small, "death_transplant_as_alive")[3] == 0
    assert data.make_target(small, "death_or_transplant")[3] == 1
    # Rows 2 and 3 leave follow-up before 3 years; row 4 dies after 3 years.
    assert data.make_target(small, "death_within_3_years").to_dict() == {0: 1, 1: 0, 4: 0}


def test_no_follow_up_or_identifier_among_predictors():
    predictors = config.BASELINE_FEATURES + config.ENGINEERED_FEATURES
    assert not set(predictors) & set(config.NON_PREDICTORS)


def test_fluid_overload_truth_table():
    ascites = pd.Series([1, 1, 1, 0, np.nan, np.nan])
    edema = pd.Series([1, 0.5, 0, 1, 0, 0.5])
    expected = [1, 1, 0, 0, 0, np.nan]
    np.testing.assert_array_equal(fluid_overload(ascites, edema), expected)


def test_engineered_features_do_not_modify_input(small):
    before = small.copy()
    result = add_engineered_features(small)
    pd.testing.assert_frame_equal(small, before)
    assert result.loc[0, "Fluid_Overload"] == 1
    assert result.loc[0, "Prothrombin_Albumin_Ratio"] == pytest.approx(12.2 / 2.6)


@pytest.mark.parametrize("strategy", IMPUTERS)
def test_imputation_leaves_no_missing_values(synthetic, strategy):
    X, _ = synthetic
    assert np.isfinite(make_preprocessor(list(X.columns), strategy).fit_transform(X)).all()


def test_knn_imputation_uses_other_columns(synthetic):
    """KNN imputation must draw on other columns, not reduce to a constant value."""
    X, _ = synthetic
    column = X.columns.get_loc("Albumin")
    X = X.copy()
    X.loc[:9, "Albumin"] = np.nan
    transformer = make_preprocessor(list(X.columns), "knn").fit(X)
    names = list(transformer[:-1].get_feature_names_out())
    imputed = transformer.transform(X)[:10, names.index("Albumin")]
    assert column >= 0 and np.unique(imputed.round(6)).size > 1


def test_preprocessing_learns_only_from_training_rows(synthetic):
    X, _ = synthetic
    train, test = X.iloc[:80], X.iloc[80:]
    fitted = make_preprocessor(list(X.columns)).fit(train)
    before = fitted.transform(train)
    extreme = test * 1000
    fitted.transform(extreme)
    np.testing.assert_array_equal(before, fitted.transform(train))
    alone = fitted.transform(test.iloc[[0]])
    np.testing.assert_allclose(alone, fitted.transform(test)[[0]])


def test_outlier_fences_come_from_training_data():
    train = np.arange(10, dtype=float).reshape(-1, 1)
    clipped = IQROutlierTreatment("clip").fit(train).transform([[1000.0], [np.nan]])
    assert clipped[0, 0] == pytest.approx(6.75 + 1.5 * 4.5)
    assert np.isnan(clipped[1, 0])
    assert np.isnan(IQROutlierTreatment("missing").fit(train).transform([[1000.0]]))[0, 0]


def test_positive_class_probability_is_not_inverted(synthetic):
    """Predicted probabilities must refer to the positive class (death)."""
    X, y = synthetic
    for name, (estimator, _) in models.candidate_models().items():
        pipeline = models.make_pipeline(estimator, list(X.columns)).fit(X, y)
        probability = pipeline.predict_proba(X)[:, 1]
        assert evaluation.metrics(y, probability, 0.5)["roc_auc"] > 0.7, name


def test_shared_folds_are_reproducible(synthetic):
    X, y = synthetic
    first, second = list(models.make_cv().split(X, y)), list(models.make_cv().split(X, y))
    assert all(np.array_equal(a[1], b[1]) for a, b in zip(first, second))


def test_one_standard_error_rule_prefers_simple_model():
    noise = np.tile([-0.05, 0.05, 0.0], 5)
    close = {"simple": 0.84 + noise, "complex": 0.85 + noise}
    distant = {"simple": 0.60 + noise, "complex": 0.85 + noise}
    assert models.select_model(close) == "simple"
    assert models.select_model(distant) == "complex"


def test_metrics_and_calibration_on_known_values():
    y = np.array([0, 0, 1, 1])
    result = evaluation.metrics(y, np.array([0.1, 0.6, 0.4, 0.9]), 0.5)
    assert (result["sensitivity"], result["specificity"]) == (0.5, 0.5)
    assert result["roc_auc"] == 0.75
    rng = np.random.default_rng(1)
    p = rng.uniform(0.05, 0.95, 20000)
    calibration = evaluation.calibration_slope_intercept(rng.binomial(1, p), p)
    assert calibration["calibration_slope"] == pytest.approx(1, abs=0.07)
    assert calibration["calibration_intercept"] == pytest.approx(0, abs=0.07)


def test_logistic_regression_pipeline_accepts_missing_values(synthetic):
    X, y = synthetic
    pipeline = models.make_pipeline(LogisticRegression(), list(X.columns)).fit(X, y)
    assert pipeline.predict(X).shape == y.shape

def test_existing_invalid_dataset_is_rejected(tmp_path):
    path = tmp_path / "cirrhosis.csv"
    path.write_bytes(b"invalid data")

    with pytest.raises(ValueError, match="Unexpected dataset checksum"):
        data.download(path)

def test_average_precision():
    y = np.array([0, 0, 1, 1])
    probabilities = np.array([0.1, 0.6, 0.4, 0.9])

    result = evaluation.metrics(y, probabilities, 0.5)

    assert result["average_precision"] == pytest.approx(5 / 6)

def test_svm_calibration_wraps_preprocessing():

    from sklearn.calibration import CalibratedClassifierCV
    from sklearn.pipeline import Pipeline

    estimator, grid = models.candidate_models()["SVM"]

    calibrated = models.make_pipeline(
        estimator,
        config.BASELINE_FEATURES
    )

    assert isinstance(calibrated, CalibratedClassifierCV)

    assert isinstance(calibrated.estimator, Pipeline)

    assert "preprocess" in calibrated.estimator.named_steps
    assert "model" in calibrated.estimator.named_steps

    assert set(grid).issubset(calibrated.get_params().keys())
