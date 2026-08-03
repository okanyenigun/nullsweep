"""Tests for RegressionFactory and RegressionImputer, including edge cases."""

import pandas as pd
import polars as pl
import pytest
from sklearn.linear_model import Ridge

from nullsweep.impute.multi.regression.factory import RegressionFactory
from nullsweep.impute.multi.regression.pandas_engine.regression import RegressionImputer


# ---------------------------------------------------------------------------
# Shared fixtures
# ---------------------------------------------------------------------------


@pytest.fixture
def df():
    """Three numeric columns; 'a' and 'b' have one null each."""
    return pd.DataFrame(
        {
            "a": [1.0, 2.0, None, 4.0, 5.0],
            "b": [2.0, None, 4.0, 5.0, 6.0],
            "c": [1.0, 2.0, 3.0, 4.0, 5.0],
        }
    )


@pytest.fixture
def fitted(df):
    return RegressionImputer().fit(df)


# ---------------------------------------------------------------------------
# RegressionFactory
# ---------------------------------------------------------------------------


class TestRegressionFactory:
    def test_none_input_raises_type_error(self):
        with pytest.raises(TypeError, match="must not be None"):
            RegressionFactory().get_handler(None)

    @pytest.mark.parametrize("bad", [{"a": 1}, [1, 2], "frame", 42])
    def test_unsupported_input_raises_type_error(self, bad):
        with pytest.raises(TypeError):
            RegressionFactory().get_handler(bad)

    def test_pandas_dataframe_returns_regression_imputer_class(self, df):
        assert RegressionFactory().get_handler(df) is RegressionImputer

    def test_polars_dataframe_returns_regression_imputer_class(self):
        pl_df = pl.DataFrame({"a": [1.0, None], "b": [None, 2.0]})
        assert RegressionFactory().get_handler(pl_df) is RegressionImputer

    def test_registry_covers_both_engines(self):
        assert set(RegressionFactory().registry) == {"pandas", "polars"}


# ---------------------------------------------------------------------------
# RegressionImputer — __init__ validation
# ---------------------------------------------------------------------------


class TestConstructor:
    def test_non_string_predictor_strategy_raises_type_error(self):
        with pytest.raises(TypeError, match="must be a string"):
            RegressionImputer(predictor_strategy=1)

    def test_invalid_predictor_strategy_raises_value_error(self):
        with pytest.raises(ValueError, match="must be one of"):
            RegressionImputer(predictor_strategy="interpolate")

    @pytest.mark.parametrize("strategy", ["mean", "median", "most_frequent"])
    def test_valid_predictor_strategies_accepted(self, strategy):
        RegressionImputer(predictor_strategy=strategy)  # must not raise

    def test_empty_column_list_raises_value_error(self):
        with pytest.raises(ValueError, match="must not be an empty list"):
            RegressionImputer(column=[])

    def test_non_string_elements_in_column_list_raises_type_error(self):
        with pytest.raises(TypeError, match="must be strings"):
            RegressionImputer(column=["a", 2])

    @pytest.mark.parametrize("col", [None, "a", ["a", "b"]])
    def test_valid_column_values_accepted(self, col):
        RegressionImputer(column=col)  # must not raise

    def test_custom_estimator_accepted(self):
        RegressionImputer(estimator=Ridge())  # must not raise

    def test_default_estimator_is_linear_regression(self):
        from sklearn.linear_model import LinearRegression

        imputer = RegressionImputer()
        assert isinstance(imputer.estimator, LinearRegression)


# ---------------------------------------------------------------------------
# RegressionImputer — fit guards
# ---------------------------------------------------------------------------


class TestFitGuards:
    def test_non_dataframe_raises_type_error(self):
        with pytest.raises(TypeError, match="pandas DataFrame"):
            RegressionImputer().fit({"a": [1, 2]})

    def test_unknown_column_raises_value_error(self, df):
        with pytest.raises(ValueError, match="not found in the DataFrame"):
            RegressionImputer(column="ghost").fit(df)

    def test_non_numeric_target_raises_value_error(self, df):
        df_with_str = df.copy()
        df_with_str["cat"] = [None, "x", "y", "z", "w"]
        with pytest.raises(ValueError, match="numeric target columns only"):
            RegressionImputer(column="cat").fit(df_with_str)

    def test_all_null_target_raises_value_error(self, df):
        df_all_null = df.copy()
        df_all_null["a"] = float("nan")  # keep float64 dtype; None converts to object
        with pytest.raises(ValueError, match="no observed values"):
            RegressionImputer(column="a").fit(df_all_null)

    def test_no_numeric_predictors_raises_value_error(self):
        # Only one column — dropping target leaves zero predictors
        single = pd.DataFrame({"a": [1.0, None, 3.0]})
        with pytest.raises(ValueError, match="No numeric predictors"):
            RegressionImputer(column="a").fit(single)

    def test_fit_returns_self(self, df):
        imputer = RegressionImputer()
        assert imputer.fit(df) is imputer

    def test_fit_populates_estimators_dict(self, df):
        imputer = RegressionImputer().fit(df)
        assert set(imputer.estimators) == {"a", "b"}

    def test_fit_with_explicit_single_column(self, df):
        imputer = RegressionImputer(column="a").fit(df)
        assert imputer.target_columns == ["a"]
        assert "a" in imputer.estimators

    def test_fit_with_explicit_column_list(self, df):
        imputer = RegressionImputer(column=["a", "b"]).fit(df)
        assert imputer.target_columns == ["a", "b"]

    def test_fit_with_custom_estimator(self, df):
        imputer = RegressionImputer(estimator=Ridge()).fit(df)
        assert imputer.estimators  # dict is non-empty

    @pytest.mark.parametrize("strategy", ["mean", "median", "most_frequent"])
    def test_fit_succeeds_with_all_predictor_strategies(self, df, strategy):
        RegressionImputer(predictor_strategy=strategy).fit(df)  # must not raise

    def test_fit_accepts_polars_dataframe(self):
        pl_df = pl.DataFrame(
            {
                "a": [1.0, 2.0, None, 4.0, 5.0],
                "b": [2.0, None, 4.0, 5.0, 6.0],
                "c": [1.0, 2.0, 3.0, 4.0, 5.0],
            }
        )
        imputer = RegressionImputer().fit(pl_df)
        assert imputer.estimators


# ---------------------------------------------------------------------------
# RegressionImputer — transform guards
# ---------------------------------------------------------------------------


class TestTransformGuards:
    def test_non_dataframe_raises_type_error(self, fitted):
        with pytest.raises(TypeError, match="pandas DataFrame"):
            fitted.transform({"a": [1, 2]})

    def test_before_fit_raises_value_error(self, df):
        with pytest.raises(ValueError, match="not been fitted"):
            RegressionImputer().transform(df)

    def test_missing_predictor_column_raises_value_error(self, df, fitted):
        with pytest.raises(ValueError, match="Predictor column"):
            fitted.transform(df.drop(columns=["c"]))

    def test_non_numeric_predictor_column_raises_value_error(self, df, fitted):
        df_bad = df.copy()
        df_bad["c"] = ["x", "y", "z", "w", "v"]
        with pytest.raises(ValueError, match="Non-numeric predictor"):
            fitted.transform(df_bad)


# ---------------------------------------------------------------------------
# RegressionImputer — transform output correctness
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
        by_steps = RegressionImputer().fit(df).transform(df)
        by_combined = RegressionImputer().fit_transform(df)
        pd.testing.assert_frame_equal(by_steps, by_combined)

    def test_imputed_values_are_numeric(self, df, fitted):
        result = fitted.transform(df)
        for col in ["a", "b"]:
            assert pd.api.types.is_numeric_dtype(result[col])

    def test_no_nulls_dataframe_passes_through_unchanged(self, df, fitted):
        complete = df.fillna(0.0)
        result = fitted.transform(complete)
        pd.testing.assert_frame_equal(result, complete)

    def test_transform_accepts_polars_dataframe(self):
        pl_df = pl.DataFrame(
            {
                "a": [1.0, 2.0, None, 4.0, 5.0],
                "b": [2.0, None, 4.0, 5.0, 6.0],
                "c": [1.0, 2.0, 3.0, 4.0, 5.0],
            }
        )
        result = RegressionImputer().fit(pl_df).transform(pl_df)
        assert isinstance(result, pl.DataFrame)
        assert result["a"].null_count() == 0
        assert result["b"].null_count() == 0
