import numpy as np
import pandas as pd
import pytest
from nullsweep.api import impute_nulls
from nullsweep.impute.single.pandas_engine.decision import SingleImputationStrategyDecider


def _coded_series(n=100, missing=5):
    # Integer-coded categorical: values in {0, 1, 2}, 0 is the clear mode.
    values = [0] * 60 + [1] * 25 + [2] * (n - 85 - missing) + [np.nan] * missing
    return pd.Series(values)


# --- the decider treats integer-coded categoricals as categorical -------------

def test_auto_treats_integer_coded_categorical_as_most_frequent():
    decider = SingleImputationStrategyDecider()
    assert decider.decide_imputation_strategy(_coded_series()) == "most_frequent"


def test_auto_keeps_high_cardinality_integer_continuous():
    # 100 distinct integer values -> exceeds cardinality cap -> stays continuous
    decider = SingleImputationStrategyDecider()
    series = pd.Series(list(range(100)) * 2, dtype="float")
    series.iloc[0] = np.nan
    assert decider.decide_imputation_strategy(series) in {"mean", "median"}


def test_auto_keeps_float_measurement_continuous():
    decider = SingleImputationStrategyDecider()
    rng = np.random.RandomState(0)
    series = pd.Series(rng.normal(50, 10, size=200))
    series.iloc[0] = np.nan
    assert decider.decide_imputation_strategy(series) in {"mean", "median"}


def test_small_sample_integer_column_stays_continuous():
    # Not enough rows to confidently call it a code.
    decider = SingleImputationStrategyDecider()
    series = pd.Series([1.0, 2.0, 2.0, 3.0, np.nan])
    assert decider.decide_imputation_strategy(series) in {"mean", "median"}


def test_toggle_off_disables_numeric_categorical_detection():
    decider = SingleImputationStrategyDecider(detect_numeric_categorical=False)
    assert decider.decide_imputation_strategy(_coded_series()) in {"mean", "median"}


# --- _is_discrete_categorical unit checks -------------------------------------

@pytest.mark.parametrize(
    "series, expected",
    [
        (_coded_series(), True),
        (pd.Series([0, 1] * 50), True),                       # binary code
        (pd.Series([True, False] * 50), True),                # boolean
        (pd.Series(list(range(100)) * 2, dtype="float"), False),  # high cardinality
        (pd.Series(np.random.RandomState(1).normal(size=200)), False),  # float spread
        (pd.Series([1.0, 2.0, 2.0, 3.0]), False),            # too few rows
        (pd.Series(["a", "b", "a"] * 50), False),            # not numeric
    ],
)
def test_is_discrete_categorical(series, expected):
    decider = SingleImputationStrategyDecider()
    assert decider._is_discrete_categorical(series) is expected


# --- end-to-end through impute_nulls ------------------------------------------

def test_impute_nulls_auto_fills_coded_column_with_mode():
    df = pd.DataFrame({"code": _coded_series()})
    result = impute_nulls(df, column="code", strategy="auto")

    assert result["code"].isna().sum() == 0
    # Missing entries were filled with the mode (0), not a fractional mean.
    filled = result["code"].dropna().unique()
    assert set(filled).issubset({0.0, 1.0, 2.0})


def test_impute_nulls_auto_toggle_off_via_strategy_params():
    # Symmetric binary code: mode is 1 or 3, mean is ~2.0 (fractional).
    series = pd.Series([1] * 48 + [3] * 47 + [np.nan] * 5)

    on = impute_nulls(pd.DataFrame({"code": series}), column="code", strategy="auto")
    # Detection on -> most_frequent -> filled with an existing code, never 2.0.
    assert 2.0 not in set(on["code"].unique())

    off = impute_nulls(
        pd.DataFrame({"code": series}),
        column="code",
        strategy="auto",
        strategy_params={"detect_numeric_categorical": False},
    )
    # Detection off -> continuous -> mean (~2.0), a value no category has.
    assert off["code"].isna().sum() == 0
    assert any(abs(v - 2.0) < 0.1 for v in off["code"].unique())


def test_explicit_mean_on_coded_column_still_works():
    # Explicit numeric strategies must remain unaffected by the auto heuristic.
    df = pd.DataFrame({"code": _coded_series()})
    result = impute_nulls(df, column="code", strategy="mean")
    assert result["code"].isna().sum() == 0
