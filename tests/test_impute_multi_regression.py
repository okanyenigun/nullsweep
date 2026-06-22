import pytest

pytest.importorskip("sklearn")

import pandas as pd

from nullsweep.api import impute_nulls
from nullsweep.impute.multi.regression.pandas_engine.regression import RegressionImputer


def test_regression_imputer_imputes_numeric_target_without_mutating_input():
    df = pd.DataFrame(
        {
            "target": [2.0, None, 6.0, None, 10.0],
            "predictor": [1.0, 2.0, 3.0, 4.0, 5.0],
            "label": ["a", "b", "c", "d", "e"],
        }
    )

    imputer = RegressionImputer(column="target").fit(df)
    result = imputer.transform(df)

    assert df["target"].isna().sum() == 2
    assert result["target"].isna().sum() == 0
    assert result.loc[1, "target"] == pytest.approx(4.0)
    assert result.loc[3, "target"] == pytest.approx(8.0)
    assert result["label"].tolist() == df["label"].tolist()


def test_regression_public_api_keeps_copy_by_default():
    df = pd.DataFrame(
        {
            "target": [2.0, None, 6.0, None, 10.0],
            "predictor": [1.0, 2.0, 3.0, 4.0, 5.0],
        }
    )

    result = impute_nulls(df, column="target", strategy="regression")

    assert df["target"].isna().sum() == 2
    assert result["target"].isna().sum() == 0


def test_regression_rejects_categorical_target():
    df = pd.DataFrame(
        {
            "target": ["x", None, "z"],
            "predictor": [1.0, 2.0, 3.0],
        }
    )

    with pytest.raises(ValueError, match="numeric target columns only"):
        RegressionImputer(column="target").fit(df)


def test_regression_rejects_all_missing_target():
    df = pd.DataFrame(
        {
            "target": [float("nan"), float("nan"), float("nan")],
            "predictor": [1.0, 2.0, 3.0],
        }
    )

    with pytest.raises(ValueError, match="no observed values"):
        RegressionImputer(column="target").fit(df)


def test_regression_rejects_missing_numeric_predictor_with_no_observed_values():
    df = pd.DataFrame(
        {
            "target": [1.0, None, 3.0],
            "predictor": [float("nan"), float("nan"), float("nan")],
            "other": ["a", "b", "c"],
        }
    )

    with pytest.raises(ValueError, match="no observed values to fill"):
        RegressionImputer(column="target").fit(df)
