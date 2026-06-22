import pandas as pd
import pytest

from nullsweep.impute.single.pandas_engine.manager import SingleImputationPandas
from nullsweep.flag.pandas_engine.indicator import MissingIndicatorPandas
from nullsweep.deletion.pandas_engine.column import ColumnDeleterPandas


def _df_missing_a():
    return pd.DataFrame({"A": [1.0, None, 3.0], "B": [1.0, 2.0, 3.0]})


def _df_missing_b():
    return pd.DataFrame({"A": [1.0, 2.0, 3.0], "B": [1.0, None, 3.0]})


# --- fit() must not overwrite the user's constructor argument ------------------

def test_single_imputer_preserves_column_arg():
    imp = SingleImputationPandas("mean", column="A")
    imp.fit_transform(_df_missing_a())
    assert imp.column == "A"               # original arg intact
    assert imp.target_columns == ["A"]     # resolved stored separately


def test_single_imputer_none_column_stays_none():
    imp = SingleImputationPandas("mean", column=None)
    imp.fit_transform(_df_missing_a())
    assert imp.column is None
    assert imp.target_columns == ["A"]


def test_missing_indicator_preserves_column_arg():
    ind = MissingIndicatorPandas(column="A")
    ind.fit_transform(_df_missing_a())
    assert ind.column == "A"
    assert ind.target_columns == ["A"]


def test_column_deleter_preserves_str_column_arg():
    deleter = ColumnDeleterPandas(column="A")
    deleter.fit(_df_missing_a())
    assert deleter.columns == "A"  # not silently converted to ["A"]


def test_regression_imputer_preserves_column_arg():
    pytest.importorskip("sklearn")
    from nullsweep.impute.multi.regression.pandas_engine.regression import RegressionImputer

    reg = RegressionImputer(column="A")
    reg.fit(pd.DataFrame({"A": [1.0, None, 3.0, 4.0], "B": [1.0, 2.0, 3.0, 4.0]}))
    assert reg.column == "A"
    assert reg.target_columns == ["A"]


# --- re-fitting on a different frame must re-resolve, not reuse stale columns --

def test_single_imputer_refit_on_different_frame_reresolves():
    imp = SingleImputationPandas("mean", column=None)

    imp.fit(_df_missing_a())
    assert imp.target_columns == ["A"]

    # Second frame has missingness in a different column; with the original arg
    # left as None, fit must re-resolve to ["B"] instead of reusing ["A"].
    result = imp.fit_transform(_df_missing_b())
    assert imp.target_columns == ["B"]
    assert result["B"].isna().sum() == 0


def test_missing_indicator_refit_on_different_frame_reresolves():
    ind = MissingIndicatorPandas(column=None)

    ind.fit(_df_missing_a())
    assert ind.target_columns == ["A"]

    result = ind.fit_transform(_df_missing_b())
    assert ind.target_columns == ["B"]
    assert "B_missing" in result.columns
    assert "A_missing" not in result.columns
