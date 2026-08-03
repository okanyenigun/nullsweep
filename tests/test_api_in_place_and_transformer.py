"""Tests for `impute_nulls(in_place=...)` and the `NullSweepImputer` transformer.

These cover two additions:

* `in_place=True` mutates the caller's pandas DataFrame uniformly (fills, added
  flag columns, dropped columns, dropped rows), and warns for Polars.
* `NullSweepImputer` separates `fit` from `transform` so statistics learned on a
  training frame are applied unchanged to new data (no train/test leakage).
"""

import numpy as np
import pandas as pd
import polars as pl
import pytest

from nullsweep import NullSweepImputer, impute_nulls


# ===========================================================================
# impute_nulls(in_place=...)
# ===========================================================================


def test_in_place_false_leaves_original_untouched(missing_df):
    original = missing_df.copy(deep=True)
    out = impute_nulls(missing_df, column="num_a", strategy="mean", in_place=False)
    # Input is unchanged; a distinct object is returned.
    pd.testing.assert_frame_equal(missing_df, original)
    assert out is not missing_df
    assert not out["num_a"].isnull().any()


def test_in_place_true_mutates_and_returns_same_object(missing_df):
    expected_fill = missing_df["num_a"].mean()
    out = impute_nulls(missing_df, column="num_a", strategy="mean", in_place=True)
    # Same object back, and the original now holds the imputed values.
    assert out is missing_df
    assert not missing_df["num_a"].isnull().any()
    assert missing_df["num_a"].iloc[1] == pytest.approx(expected_fill)


def test_in_place_true_flag_adds_columns_to_original(missing_df):
    out = impute_nulls(missing_df, column="num_a", strategy="flag", in_place=True)
    assert out is missing_df
    assert "num_a_missing" in missing_df.columns
    assert missing_df["num_a_missing"].tolist() == [0, 1, 0, 0, 1]


def test_in_place_true_delete_column_drops_from_original(missing_df):
    out = impute_nulls(missing_df, column="num_a", strategy="delete_column", in_place=True)
    assert out is missing_df
    assert "num_a" not in missing_df.columns
    assert "num_b" in missing_df.columns


def test_in_place_true_listwise_drops_rows_from_original():
    df = pd.DataFrame({"a": [1.0, np.nan, 3.0], "b": [4.0, 5.0, 6.0]})
    out = impute_nulls(df, strategy="listwise", in_place=True)
    assert out is df
    # The row with the missing value is gone from the original object.
    assert len(df) == 2
    assert not df["a"].isnull().any()


def test_in_place_true_polars_warns_and_returns_new_frame(missing_pl_df):
    with pytest.warns(UserWarning, match="Polars"):
        out = impute_nulls(missing_pl_df, column="num_a", strategy="mean", in_place=True)
    assert isinstance(out, pl.DataFrame)


def test_in_place_rejects_non_bool(missing_df):
    with pytest.raises(TypeError):
        impute_nulls(missing_df, column="num_a", strategy="mean", in_place="yes")


# ===========================================================================
# NullSweepImputer (fit/transform)
# ===========================================================================


def test_transformer_applies_training_mean_to_test_no_leakage():
    # Train mean of `a` is 2.0; test values are all different, so a leaking
    # implementation (recomputing on test) would fill with 20.0, not 2.0.
    train = pd.DataFrame({"a": [1.0, 2.0, 3.0, np.nan], "b": [1.0, 2.0, 3.0, 4.0]})
    test = pd.DataFrame({"a": [10.0, np.nan, 30.0], "b": [5.0, 6.0, 7.0]})

    imp = NullSweepImputer(column="a", strategy="mean").fit(train)
    out = imp.transform(test)

    assert out["a"].iloc[1] == pytest.approx(2.0)  # train mean, not test mean
    # Original test frame is not mutated.
    assert test["a"].isnull().any()


def test_transformer_transform_before_fit_raises(missing_df):
    imp = NullSweepImputer(column="num_a", strategy="mean")
    with pytest.raises(RuntimeError):
        imp.transform(missing_df)


def test_transformer_fit_transform_matches_impute_nulls(missing_df):
    from_transformer = NullSweepImputer(column="num_a", strategy="median").fit_transform(
        missing_df
    )
    from_function = impute_nulls(missing_df, column="num_a", strategy="median")
    pd.testing.assert_frame_equal(from_transformer, from_function)


def test_transformer_auto_strategy_locks_in_at_fit():
    # `auto` picks median for the skewed training column; the same fill value is
    # reused on test data.
    train = pd.DataFrame(
        {"a": [1.0, 1.0, 1.0, 100.0, np.nan], "b": [1.0, 2.0, 3.0, 4.0, 5.0]}
    )
    test = pd.DataFrame({"a": [np.nan, 5.0], "b": [9.0, 10.0]})
    imp = NullSweepImputer(column="a", strategy="auto").fit(train)
    out = imp.transform(test)
    assert not out["a"].isnull().any()


def test_transformer_reuses_knn_model_across_frames():
    train = pd.DataFrame(
        {
            "a": [1.0, 2.0, 3.0, 4.0, np.nan],
            "b": [2.0, 4.0, 6.0, 8.0, 10.0],
            "c": [1.0, 1.0, 1.0, 1.0, 1.0],
        }
    )
    test = pd.DataFrame({"a": [np.nan, 2.0], "b": [2.0, 4.0], "c": [1.0, 1.0]})
    imp = NullSweepImputer(column="a", strategy="knn").fit(train)
    out = imp.transform(test)
    assert isinstance(out, pd.DataFrame)
    assert not out["a"].isnull().any()


def test_transformer_works_with_polars(missing_pl_df):
    imp = NullSweepImputer(column="num_a", strategy="mean").fit(missing_pl_df)
    out = imp.transform(missing_pl_df)
    assert isinstance(out, pl.DataFrame)
    assert out["num_a"].null_count() == 0


def test_transformer_rejects_bad_strategy_type():
    with pytest.raises(TypeError):
        NullSweepImputer(strategy=123)
