"""Tests for MiceFactory and MICEImputer, including edge cases."""

import pandas as pd
import polars as pl
import pytest

from nullsweep.impute.multi.mice.factory import MiceFactory
from nullsweep.impute.multi.mice.pandas_engine.mice import MICEImputer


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
    return MICEImputer(random_state=0).fit(df)


# ---------------------------------------------------------------------------
# MiceFactory
# ---------------------------------------------------------------------------


class TestMiceFactory:
    def test_none_input_raises_type_error(self):
        with pytest.raises(TypeError, match="must not be None"):
            MiceFactory().get_handler(None)

    @pytest.mark.parametrize("bad", [{"a": 1}, [1, 2], "frame", 42])
    def test_unsupported_input_raises_type_error(self, bad):
        with pytest.raises(TypeError):
            MiceFactory().get_handler(bad)

    def test_pandas_dataframe_returns_mice_imputer_class(self, df):
        handler = MiceFactory().get_handler(df)
        assert handler is MICEImputer

    def test_polars_dataframe_returns_mice_imputer_class(self):
        pl_df = pl.DataFrame({"a": [1.0, None], "b": [None, 2.0]})
        handler = MiceFactory().get_handler(pl_df)
        assert handler is MICEImputer

    def test_registry_covers_both_engines(self):
        assert set(MiceFactory().registry) == {"pandas", "polars"}


# ---------------------------------------------------------------------------
# MICEImputer — __init__ validation
# ---------------------------------------------------------------------------


class TestConstructor:
    def test_bool_max_iter_raises_type_error(self):
        with pytest.raises(TypeError, match="not bool"):
            MICEImputer(max_iter=True)

    def test_non_int_max_iter_raises_value_error(self):
        with pytest.raises(ValueError, match="positive integer"):
            MICEImputer(max_iter=1.5)

    def test_zero_max_iter_raises_value_error(self):
        with pytest.raises(ValueError, match="positive integer"):
            MICEImputer(max_iter=0)

    def test_negative_max_iter_raises_value_error(self):
        with pytest.raises(ValueError, match="positive integer"):
            MICEImputer(max_iter=-5)

    def test_empty_column_list_raises_value_error(self):
        with pytest.raises(ValueError, match="must not be an empty list"):
            MICEImputer(column=[])

    def test_non_string_elements_in_column_list_raises_type_error(self):
        with pytest.raises(TypeError, match="must be strings"):
            MICEImputer(column=["a", 2])

    @pytest.mark.parametrize("col", [None, "a", ["a", "b"]])
    def test_valid_column_values_accepted(self, col):
        MICEImputer(column=col)  # must not raise

    @pytest.mark.parametrize("n", [1, 5, 20])
    def test_valid_max_iter_accepted(self, n):
        MICEImputer(max_iter=n)  # must not raise

    def test_estimator_and_random_state_accepted(self):
        from sklearn.linear_model import BayesianRidge

        MICEImputer(estimator=BayesianRidge(), random_state=42)  # must not raise


# ---------------------------------------------------------------------------
# MICEImputer — fit guards
# ---------------------------------------------------------------------------


class TestFitGuards:
    def test_non_dataframe_raises_type_error(self):
        with pytest.raises(TypeError, match="pandas DataFrame"):
            MICEImputer().fit({"a": [1, 2]})

    def test_unknown_column_raises_value_error(self, df):
        with pytest.raises(ValueError, match="not found in the DataFrame"):
            MICEImputer(column="ghost").fit(df)

    def test_no_missing_values_in_target_raises_value_error(self):
        complete = pd.DataFrame({"a": [1.0, 2.0], "b": [3.0, 4.0]})
        with pytest.raises(ValueError, match="No missing values"):
            MICEImputer().fit(complete)

    def test_non_numeric_target_raises_value_error(self, df):
        df_with_str = df.copy()
        df_with_str["cat"] = [None, "x", "y", "z"]
        with pytest.raises(ValueError, match="numeric target columns only"):
            MICEImputer(column="cat").fit(df_with_str)

    def test_too_few_numeric_columns_raises_value_error(self):
        single_col = pd.DataFrame({"a": [1.0, None, 3.0]})
        with pytest.raises(ValueError, match="at least two numeric columns"):
            MICEImputer().fit(single_col)

    def test_fit_returns_self(self, df):
        imputer = MICEImputer(random_state=0)
        assert imputer.fit(df) is imputer

    def test_fit_sets_imputer_and_columns(self, df):
        imputer = MICEImputer(random_state=0).fit(df)
        assert imputer.imputer is not None
        assert imputer.target_columns == ["a", "b"]
        assert set(imputer.feature_columns) == {"a", "b", "c"}

    def test_fit_with_explicit_single_column(self, df):
        imputer = MICEImputer(column="a", random_state=0).fit(df)
        assert imputer.target_columns == ["a"]

    def test_fit_with_explicit_column_list(self, df):
        imputer = MICEImputer(column=["a", "b"], random_state=0).fit(df)
        assert imputer.target_columns == ["a", "b"]

    def test_fit_accepts_polars_dataframe(self):
        """@to_pandas decorator converts Polars input transparently."""
        pl_df = pl.DataFrame(
            {
                "a": [1.0, 2.0, None, 4.0],
                "b": [2.0, None, 4.0, 5.0],
                "c": [1.0, 2.0, 3.0, 4.0],
            }
        )
        imputer = MICEImputer(random_state=0).fit(pl_df)
        assert imputer.imputer is not None


# ---------------------------------------------------------------------------
# MICEImputer — transform guards
# ---------------------------------------------------------------------------


class TestTransformGuards:
    def test_non_dataframe_raises_type_error(self, fitted):
        with pytest.raises(TypeError, match="pandas DataFrame"):
            fitted.transform({"a": [1, 2]})

    def test_before_fit_raises_value_error(self, df):
        with pytest.raises(ValueError, match="not been fitted"):
            MICEImputer().transform(df)

    def test_missing_feature_column_in_transform_raises_value_error(self, df):
        fitted = MICEImputer(random_state=0).fit(df)
        with pytest.raises(ValueError, match="Feature column"):
            fitted.transform(df.drop(columns=["c"]))


# ---------------------------------------------------------------------------
# MICEImputer — transform output correctness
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
        w1 = MICEImputer(random_state=0).fit(df)
        by_steps = w1.transform(df)
        by_combined = MICEImputer(random_state=0).fit_transform(df)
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
        result = MICEImputer(random_state=0).fit(pl_df).transform(pl_df)
        assert isinstance(result, pl.DataFrame)
        assert result["a"].null_count() == 0
        assert result["b"].null_count() == 0
