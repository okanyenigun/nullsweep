"""Tests for KnnFactory and KNNImputerWrapper, including edge cases."""

import numpy as np
import pandas as pd
import polars as pl
import pytest

from nullsweep.impute.multi.knn.factory import KnnFactory
from nullsweep.impute.multi.knn.pandas_engine.knn import KNNImputerWrapper


# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def df():
    """Three numeric columns; 'a' and 'b' have one null each."""
    return pd.DataFrame(
        {
            "a": [1.0, 2.0, None, 4.0],
            "b": [2.0, None, 4.0, 5.0],
            "c": [1.0, 2.0, 3.0, 4.0],
        }
    )


@pytest.fixture
def fitted(df):
    return KNNImputerWrapper().fit(df)


# ---------------------------------------------------------------------------
# KnnFactory
# ---------------------------------------------------------------------------


class TestKnnFactory:
    def test_none_input_raises_type_error(self):
        with pytest.raises(TypeError, match="must not be None"):
            KnnFactory().get_handler(None)

    @pytest.mark.parametrize("bad", [{"a": 1}, [1, 2], "frame", 42])
    def test_unsupported_input_raises_type_error(self, bad):
        with pytest.raises(TypeError):
            KnnFactory().get_handler(bad)

    def test_pandas_dataframe_returns_knn_wrapper_class(self, df):
        handler = KnnFactory().get_handler(df)
        assert handler is KNNImputerWrapper

    def test_polars_dataframe_returns_knn_wrapper_class(self):
        pl_df = pl.DataFrame({"a": [1.0, None], "b": [None, 2.0]})
        handler = KnnFactory().get_handler(pl_df)
        assert handler is KNNImputerWrapper

    def test_registry_covers_both_engines(self):
        assert set(KnnFactory().registry) == {"pandas", "polars"}


# ---------------------------------------------------------------------------
# KNNImputerWrapper — __init__ validation
# ---------------------------------------------------------------------------


class TestConstructor:
    def test_bool_n_neighbors_raises_type_error(self):
        with pytest.raises(TypeError, match="not bool"):
            KNNImputerWrapper(n_neighbors=True)

    def test_non_int_n_neighbors_raises_value_error(self):
        with pytest.raises(ValueError, match="positive integer"):
            KNNImputerWrapper(n_neighbors=2.5)

    def test_zero_n_neighbors_raises_value_error(self):
        with pytest.raises(ValueError, match="positive integer"):
            KNNImputerWrapper(n_neighbors=0)

    def test_negative_n_neighbors_raises_value_error(self):
        with pytest.raises(ValueError, match="positive integer"):
            KNNImputerWrapper(n_neighbors=-3)

    def test_empty_column_list_raises_value_error(self):
        with pytest.raises(ValueError, match="must not be an empty list"):
            KNNImputerWrapper(column=[])

    def test_non_string_elements_in_column_list_raises_type_error(self):
        with pytest.raises(TypeError, match="must be strings"):
            KNNImputerWrapper(column=["a", 1])

    @pytest.mark.parametrize("col", [None, "a", ["a", "b"]])
    def test_valid_column_values_accepted(self, col):
        KNNImputerWrapper(column=col)  # must not raise

    @pytest.mark.parametrize("n", [1, 3, 10])
    def test_valid_n_neighbors_accepted(self, n):
        KNNImputerWrapper(n_neighbors=n)  # must not raise


# ---------------------------------------------------------------------------
# KNNImputerWrapper — fit guards
# ---------------------------------------------------------------------------


class TestFitGuards:
    def test_non_dataframe_raises_type_error(self):
        with pytest.raises(TypeError, match="pandas DataFrame"):
            KNNImputerWrapper().fit({"a": [1, 2]})

    def test_unknown_column_raises_value_error(self, df):
        with pytest.raises(ValueError, match="not found in the DataFrame"):
            KNNImputerWrapper(column="ghost").fit(df)

    def test_no_missing_values_in_target_raises_value_error(self):
        complete = pd.DataFrame({"a": [1.0, 2.0], "b": [3.0, 4.0]})
        with pytest.raises(ValueError, match="No missing values"):
            KNNImputerWrapper().fit(complete)

    def test_non_numeric_target_raises_value_error(self, df):
        df_with_str = df.copy()
        df_with_str["cat"] = [None, "x", "y", "z"]
        with pytest.raises(ValueError, match="numeric target columns only"):
            KNNImputerWrapper(column="cat").fit(df_with_str)

    def test_too_few_numeric_columns_raises_value_error(self):
        single_col = pd.DataFrame({"a": [1.0, None, 3.0]})
        with pytest.raises(ValueError, match="at least two numeric columns"):
            KNNImputerWrapper().fit(single_col)

    def test_fit_returns_self(self, df):
        wrapper = KNNImputerWrapper()
        assert wrapper.fit(df) is wrapper

    def test_fit_sets_imputer_and_columns(self, df):
        wrapper = KNNImputerWrapper().fit(df)
        assert wrapper.imputer is not None
        assert wrapper.target_columns == ["a", "b"]
        assert set(wrapper.feature_columns) == {"a", "b", "c"}

    def test_fit_with_explicit_single_column(self, df):
        wrapper = KNNImputerWrapper(column="a").fit(df)
        assert wrapper.target_columns == ["a"]

    def test_fit_with_explicit_column_list(self, df):
        wrapper = KNNImputerWrapper(column=["a", "b"]).fit(df)
        assert wrapper.target_columns == ["a", "b"]

    def test_fit_accepts_polars_dataframe(self):
        """@to_pandas decorator converts Polars input transparently."""
        pl_df = pl.DataFrame(
            {
                "a": [1.0, 2.0, None, 4.0],
                "b": [2.0, None, 4.0, 5.0],
                "c": [1.0, 2.0, 3.0, 4.0],
            }
        )
        wrapper = KNNImputerWrapper().fit(pl_df)
        assert wrapper.imputer is not None


# ---------------------------------------------------------------------------
# KNNImputerWrapper — transform guards
# ---------------------------------------------------------------------------


class TestTransformGuards:
    def test_non_dataframe_raises_type_error(self, fitted):
        with pytest.raises(TypeError, match="pandas DataFrame"):
            fitted.transform({"a": [1, 2]})

    def test_before_fit_raises_value_error(self, df):
        with pytest.raises(ValueError, match="not been fitted"):
            KNNImputerWrapper().transform(df)

    def test_missing_feature_column_in_transform_raises_value_error(self, df):
        fitted = KNNImputerWrapper().fit(df)
        df_missing_col = df.drop(columns=["c"])
        with pytest.raises(ValueError, match="Feature column"):
            fitted.transform(df_missing_col)


# ---------------------------------------------------------------------------
# KNNImputerWrapper — transform output correctness
# ---------------------------------------------------------------------------


class TestTransformOutput:
    def test_target_nulls_are_filled(self, df, fitted):
        result = fitted.transform(df)
        assert result["a"].isnull().sum() == 0
        assert result["b"].isnull().sum() == 0

    def test_non_target_columns_are_unchanged(self, df, fitted):
        result = fitted.transform(df)
        pd.testing.assert_series_equal(result["c"], df["c"])

    def test_input_dataframe_is_not_mutated(self, df, fitted):
        null_counts_before = df.isnull().sum().to_dict()
        fitted.transform(df)
        assert df.isnull().sum().to_dict() == null_counts_before

    def test_column_count_unchanged(self, df, fitted):
        result = fitted.transform(df)
        assert list(result.columns) == list(df.columns)

    def test_row_count_unchanged(self, df, fitted):
        result = fitted.transform(df)
        assert len(result) == len(df)

    def test_fit_transform_equivalent_to_fit_then_transform(self, df):
        w1 = KNNImputerWrapper().fit(df)
        by_steps = w1.transform(df)
        by_combined = KNNImputerWrapper().fit_transform(df)
        pd.testing.assert_frame_equal(by_steps, by_combined)

    def test_imputed_values_are_numeric(self, df, fitted):
        result = fitted.transform(df)
        for col in ["a", "b"]:
            assert pd.api.types.is_numeric_dtype(result[col])

    def test_transform_accepts_polars_dataframe(self):
        """@to_pandas + result conversion returns a Polars DataFrame."""
        pl_df = pl.DataFrame(
            {
                "a": [1.0, 2.0, None, 4.0],
                "b": [2.0, None, 4.0, 5.0],
                "c": [1.0, 2.0, 3.0, 4.0],
            }
        )
        result = KNNImputerWrapper().fit(pl_df).transform(pl_df)
        assert isinstance(result, pl.DataFrame)
        assert result["a"].null_count() == 0
        assert result["b"].null_count() == 0
