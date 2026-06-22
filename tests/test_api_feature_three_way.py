import numpy as np
import pandas as pd
import pytest

pytest.importorskip("statsmodels")
pytest.importorskip("scipy")

import nullsweep as ns


def _sigmoid(z):
    return 1.0 / (1.0 + np.exp(-z))


def test_numeric_mar_reports_mar_evidence():
    rng = np.random.RandomState(7)
    n = 800
    a = rng.normal(0, 1, n)
    df = pd.DataFrame({"A": a, "B": rng.normal(0, 1, n)})
    df.loc[rng.rand(n) < _sigmoid(1.5 * a), "B"] = np.nan

    label, details = ns.detect_feature_pattern(df, "B")

    assert label == "MAR_evidence"
    assert "mar_predictors" in details
    assert details["mar_predictors"]["A"] is True


def test_mcar_feature_reports_mcar_consistent():
    rng = np.random.RandomState(3)
    n = 700
    a = rng.normal(0, 1, n)
    df = pd.DataFrame({"A": a, "C": rng.normal(0, 1, n), "B": 0.5 * a + rng.normal(0, 1, n)})
    df.loc[rng.rand(n) < 0.3, "B"] = np.nan

    label, details = ns.detect_feature_pattern(df, "B")

    assert label == "MCAR_consistent"
    assert details["mcar_test"]["applicable"] is True
    assert details["mcar_test"]["reject_mcar"] is False


def test_run_mcar_test_false_never_reports_mcar():
    rng = np.random.RandomState(3)
    n = 700
    a = rng.normal(0, 1, n)
    df = pd.DataFrame({"A": a, "C": rng.normal(0, 1, n), "B": 0.5 * a + rng.normal(0, 1, n)})
    df.loc[rng.rand(n) < 0.3, "B"] = np.nan

    label, details = ns.detect_feature_pattern(df, "B", run_mcar_test=False)

    assert label == "undetermined"
    assert "mcar_test" not in details


def test_invalid_feature_raises():
    df = pd.DataFrame({"A": [1.0, None, 3.0]})
    with pytest.raises(ValueError, match="not found in the DataFrame columns"):
        ns.detect_feature_pattern(df, "missing_col")


def test_threshold_forwarding_changes_outcome():
    # A real but moderate categorical signal: suppressed at the default gate,
    # surfaced when the pseudo-R^2 gate is relaxed via the public API.
    rng = np.random.RandomState(7)
    n = 800
    cat = rng.choice(["x", "y", "z"], n)
    df = pd.DataFrame({"A": rng.normal(0, 1, n), "cat": cat, "B": rng.normal(0, 1, n)})
    df.loc[rng.rand(n) < np.where(cat == "x", 0.6, 0.15), "B"] = np.nan

    default_label, _ = ns.detect_feature_pattern(df, "B")
    sensitive_label, details = ns.detect_feature_pattern(
        df, "B", pseudo_r_squared_threshold=0.02
    )

    assert default_label != "MAR_evidence"
    assert sensitive_label == "MAR_evidence"
    assert details["mar_predictors"]["cat"] is True
