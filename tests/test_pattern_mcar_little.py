import numpy as np
import pandas as pd
import pytest

pytest.importorskip("scipy")

import nullsweep as ns
from nullsweep.patterns.mcar.little import (
    little_mcar_test,
    MCAR_CONSISTENT,
    NOT_MCAR,
    UNDETERMINED,
)


def _correlated(n, seed):
    rng = np.random.RandomState(seed)
    a = rng.normal(0, 1, n)
    b = 0.7 * a + rng.normal(0, 1, n)
    c = rng.normal(5, 2, n)
    return pd.DataFrame({"A": a, "B": b, "C": c}), rng


def test_mcar_data_is_not_rejected():
    df, rng = _correlated(600, 0)
    df.loc[rng.rand(len(df)) < 0.3, "B"] = np.nan
    result = little_mcar_test(df)

    assert result["applicable"] is True
    assert result["reject_mcar"] is False
    assert result["label"] == MCAR_CONSISTENT
    assert result["p_value"] > 0.05


def test_mar_data_is_rejected():
    df, rng = _correlated(600, 1)
    df.loc[df["A"] > np.percentile(df["A"], 60), "B"] = np.nan
    result = little_mcar_test(df)

    assert result["applicable"] is True
    assert result["reject_mcar"] is True
    assert result["label"] == NOT_MCAR
    assert result["p_value"] < 0.05


def test_no_missing_is_not_applicable():
    df, _ = _correlated(100, 2)
    result = little_mcar_test(df)

    assert result["applicable"] is False
    assert result["label"] == UNDETERMINED
    assert "not applicable" in result["message"]


def test_single_numeric_column_is_not_applicable():
    df = pd.DataFrame({"A": [1.0, np.nan, 3.0, 4.0], "name": ["a", "b", "c", "d"]})
    result = little_mcar_test(df)

    assert result["applicable"] is False
    assert result["n_variables"] < 2


def test_statistic_and_dof_are_populated_when_applicable():
    df, rng = _correlated(400, 3)
    df.loc[rng.rand(len(df)) < 0.25, "C"] = np.nan
    result = little_mcar_test(df)

    assert isinstance(result["statistic"], float)
    assert isinstance(result["df"], int)
    assert result["df"] > 0


def test_detect_mcar_api_returns_label_and_details():
    df, rng = _correlated(500, 4)
    df.loc[rng.rand(len(df)) < 0.3, "B"] = np.nan
    label, details = ns.detect_mcar(df)

    assert label in {MCAR_CONSISTENT, NOT_MCAR}
    assert details["label"] == label
    assert "p_value" in details


def test_little_mcar_supports_polars():
    pl = pytest.importorskip("polars")
    pdf, rng = _correlated(400, 5)
    pdf.loc[rng.rand(len(pdf)) < 0.3, "B"] = np.nan
    result = little_mcar_test(pl.DataFrame(pdf))

    assert result["applicable"] is True
    assert result["label"] in {MCAR_CONSISTENT, NOT_MCAR}
