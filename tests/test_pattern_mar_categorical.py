import numpy as np
import pandas as pd
import pytest

pytest.importorskip("statsmodels")

import nullsweep as ns
from nullsweep.patterns.mar.pandas_lr import MarLRPandas


def _categorical_mar(n=800, seed=7):
    rng = np.random.RandomState(seed)
    cat = rng.choice(["x", "y", "z"], n)
    df = pd.DataFrame({
        "A": rng.normal(0, 1, n),
        "cat": cat,
        "B": rng.normal(0, 1, n),
    })
    # B goes missing more often when cat == "x" (probabilistic MAR).
    pmiss = np.where(cat == "x", 0.6, 0.15)
    df.loc[rng.rand(n) < pmiss, "B"] = np.nan
    return df


def test_categorical_predictor_detected_with_sensitive_threshold():
    df = _categorical_mar()
    mar = MarLRPandas(df, "B", pseudo_r_squared_threshold=0.02)
    flag, mappings = mar.detect_pattern()

    assert flag is True
    assert mappings["cat"] is True


def test_categorical_predictor_excluded_when_disabled():
    df = _categorical_mar()
    mar = MarLRPandas(df, "B", include_categorical=False, pseudo_r_squared_threshold=0.02)
    flag, mappings = mar.detect_pattern()

    assert "cat" not in mappings  # only numeric candidate 'A' considered
    assert "A" in mappings


def test_strong_pseudo_r2_gate_suppresses_real_signal_by_default():
    # Documents the trade-off: the same real signal is missed at the default gate.
    df = _categorical_mar()
    flag_default, _ = MarLRPandas(df, "B").detect_pattern()
    flag_sensitive, _ = MarLRPandas(df, "B", pseudo_r_squared_threshold=0.02).detect_pattern()

    assert flag_default is False
    assert flag_sensitive is True


def test_constant_categorical_candidate_is_false_not_error():
    df = pd.DataFrame({
        "const": ["a"] * 20,
        "B": [1.0, np.nan] * 10,
    })
    mar = MarLRPandas(df, "B")
    flag, mappings = mar.detect_pattern()

    assert mappings["const"] is False


def test_multivariate_mode_detects_numeric_mar():
    rng = np.random.RandomState(11)
    n = 800
    a = rng.normal(0, 1, n)
    df = pd.DataFrame({"A": a, "D": a + rng.normal(0, 0.3, n), "B": rng.normal(0, 1, n)})
    df.loc[rng.rand(n) < 1 / (1 + np.exp(-2 * a)), "B"] = np.nan

    mar = MarLRPandas(df, "B", multivariate=True)
    flag, mappings = mar.detect_pattern()

    assert flag is True
    assert set(mappings) == {"A", "D"}


def test_detect_feature_pattern_supports_polars_categorical():
    pl = pytest.importorskip("polars")
    df = _categorical_mar()
    label, details = ns.detect_feature_pattern(
        pl.DataFrame(df), "B", pseudo_r_squared_threshold=0.02
    )

    assert label == "MAR_evidence"
    assert details["mar_predictors"]["cat"] is True
