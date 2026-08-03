"""Tests for SimpleImputerWrapper and SingleCategoricalImputer, including edge cases."""

import pandas as pd
import pytest

from nullsweep.impute.single.pandas_engine.continuous import SimpleImputerWrapper
from nullsweep.impute.single.pandas_engine.categorical import SingleCategoricalImputer


# ===========================================================================
# SimpleImputerWrapper
# ===========================================================================


@pytest.fixture
def num_df():
    return pd.DataFrame(
        {
            "value": [1.0, 2.0, None, 4.0, None],
            "other": [10.0, 20.0, 30.0, 40.0, 50.0],
        }
    )


class TestSimpleImputerWrapperConstructor:
    def test_non_string_strategy_raises_type_error(self):
        with pytest.raises(TypeError, match="strategy.*must be a string"):
            SimpleImputerWrapper(column="value", strategy=1)

    def test_invalid_strategy_raises_value_error(self):
        with pytest.raises(ValueError, match="Strategy must be one of"):
            SimpleImputerWrapper(column="value", strategy="unknown")

    @pytest.mark.parametrize(
        "strategy", ["mean", "median", "most_frequent", "constant"]
    )
    def test_valid_strategies_accepted(self, strategy):
        SimpleImputerWrapper(column="value", strategy=strategy)

    def test_non_string_column_raises_type_error(self):
        with pytest.raises(TypeError, match="'column' must be a non-empty string"):
            SimpleImputerWrapper(column=123)

    def test_empty_string_column_raises_type_error(self):
        with pytest.raises(TypeError, match="'column' must be a non-empty string"):
            SimpleImputerWrapper(column="")


class TestSimpleImputerWrapperFit:
    def test_non_dataframe_raises_type_error(self):
        with pytest.raises(TypeError, match="pandas DataFrame"):
            SimpleImputerWrapper(column="value").fit({"value": [1, None]})

    def test_unknown_column_raises_value_error(self, num_df):
        with pytest.raises(ValueError, match="not found in the DataFrame"):
            SimpleImputerWrapper(column="ghost").fit(num_df)

    def test_all_null_column_mean_raises_value_error(self):
        df = pd.DataFrame({"value": [None, None, None]})
        with pytest.raises(ValueError, match="no non-missing values"):
            SimpleImputerWrapper(column="value", strategy="mean").fit(df)

    def test_all_null_column_median_raises_value_error(self):
        df = pd.DataFrame({"value": [None, None, None]})
        with pytest.raises(ValueError, match="no non-missing values"):
            SimpleImputerWrapper(column="value", strategy="median").fit(df)

    def test_all_null_column_most_frequent_raises_value_error(self):
        df = pd.DataFrame({"value": [None, None, None]})
        with pytest.raises(ValueError, match="No non-missing values"):
            SimpleImputerWrapper(column="value", strategy="most_frequent").fit(df)

    def test_constant_without_fill_value_raises_value_error(self, num_df):
        with pytest.raises(ValueError, match="fill_value.*must be specified"):
            SimpleImputerWrapper(column="value", strategy="constant").fit(num_df)

    def test_fit_returns_self(self, num_df):
        w = SimpleImputerWrapper(column="value", strategy="mean")
        assert w.fit(num_df) is w

    def test_mean_sets_correct_impute_value(self, num_df):
        w = SimpleImputerWrapper(column="value", strategy="mean").fit(num_df)
        assert w.impute_value == pytest.approx(7.0 / 3)  # mean([1,2,4])

    def test_median_sets_correct_impute_value(self, num_df):
        w = SimpleImputerWrapper(column="value", strategy="median").fit(num_df)
        assert w.impute_value == pytest.approx(2.0)

    def test_most_frequent_sets_correct_impute_value(self):
        df = pd.DataFrame({"value": [1.0, 2.0, 2.0, None]})
        w = SimpleImputerWrapper(column="value", strategy="most_frequent").fit(df)
        assert w.impute_value == 2.0

    def test_constant_sets_fill_value(self, num_df):
        w = SimpleImputerWrapper(
            column="value", strategy="constant", fill_value=99
        ).fit(num_df)
        assert w.impute_value == 99


class TestSimpleImputerWrapperTransform:
    def test_non_dataframe_raises_type_error(self, num_df):
        w = SimpleImputerWrapper(column="value", strategy="mean").fit(num_df)
        with pytest.raises(TypeError, match="pandas DataFrame"):
            w.transform({"value": [1, None]})

    def test_before_fit_raises_value_error(self, num_df):
        with pytest.raises(ValueError, match="not been fitted"):
            SimpleImputerWrapper(column="value", strategy="mean").transform(num_df)

    def test_unknown_column_in_transform_raises_value_error(self, num_df):
        w = SimpleImputerWrapper(column="value", strategy="mean").fit(num_df)
        with pytest.raises(ValueError, match="not found in the DataFrame"):
            w.transform(num_df.drop(columns=["value"]))

    def test_nulls_are_filled(self, num_df):
        result = (
            SimpleImputerWrapper(column="value", strategy="mean")
            .fit(num_df)
            .transform(num_df)
        )
        assert result["value"].isnull().sum() == 0

    def test_input_not_mutated(self, num_df):
        null_count_before = num_df["value"].isnull().sum()
        SimpleImputerWrapper(column="value", strategy="mean").fit(num_df).transform(
            num_df
        )
        assert num_df["value"].isnull().sum() == null_count_before

    def test_other_columns_unchanged(self, num_df):
        result = (
            SimpleImputerWrapper(column="value", strategy="mean")
            .fit(num_df)
            .transform(num_df)
        )
        pd.testing.assert_series_equal(result["other"], num_df["other"])

    def test_constant_fills_with_specified_value(self, num_df):
        result = (
            SimpleImputerWrapper(column="value", strategy="constant", fill_value=-1)
            .fit(num_df)
            .transform(num_df)
        )
        assert (result["value"] == -1).sum() == 2  # two nulls were filled

    def test_fit_transform_equivalent_to_fit_then_transform(self, num_df):
        by_steps = (
            SimpleImputerWrapper(column="value", strategy="mean")
            .fit(num_df)
            .transform(num_df)
        )
        by_combined = SimpleImputerWrapper(
            column="value", strategy="mean"
        ).fit_transform(num_df)
        pd.testing.assert_frame_equal(by_steps, by_combined)

    def test_no_nulls_column_unchanged(self):
        df = pd.DataFrame({"value": [1.0, 2.0, 3.0]})
        result = (
            SimpleImputerWrapper(column="value", strategy="mean").fit(df).transform(df)
        )
        pd.testing.assert_series_equal(result["value"], df["value"])


# ===========================================================================
# SingleCategoricalImputer
# ===========================================================================


@pytest.fixture
def cat_df():
    return pd.DataFrame(
        {
            "color": ["red", "blue", "red", None, "blue", None],
            "other": [1, 2, 3, 4, 5, 6],
        }
    )


class TestSingleCategoricalImputerConstructor:
    def test_non_string_strategy_raises_type_error(self):
        with pytest.raises(TypeError, match="strategy.*must be a string"):
            SingleCategoricalImputer(column="color", strategy=1)

    def test_invalid_strategy_raises_value_error(self):
        with pytest.raises(ValueError, match="Strategy must be one of"):
            SingleCategoricalImputer(column="color", strategy="mean")

    @pytest.mark.parametrize(
        "strategy", ["most_frequent", "constant", "least_frequent"]
    )
    def test_valid_strategies_accepted(self, strategy):
        SingleCategoricalImputer(column="color", strategy=strategy)

    def test_non_string_column_raises_type_error(self):
        with pytest.raises(TypeError, match="'column' must be a non-empty string"):
            SingleCategoricalImputer(column=42)

    def test_empty_string_column_raises_type_error(self):
        with pytest.raises(TypeError, match="'column' must be a non-empty string"):
            SingleCategoricalImputer(column="")


class TestSingleCategoricalImputerFit:
    def test_non_dataframe_raises_type_error(self):
        with pytest.raises(TypeError, match="pandas DataFrame"):
            SingleCategoricalImputer(column="color").fit({"color": ["a", None]})

    def test_unknown_column_raises_value_error(self, cat_df):
        with pytest.raises(ValueError, match="not found in the DataFrame"):
            SingleCategoricalImputer(column="ghost").fit(cat_df)

    def test_all_null_most_frequent_raises_value_error(self):
        df = pd.DataFrame({"color": [None, None]})
        with pytest.raises(ValueError, match="No non-missing values"):
            SingleCategoricalImputer(column="color", strategy="most_frequent").fit(df)

    def test_all_null_least_frequent_raises_value_error(self):
        df = pd.DataFrame({"color": [None, None]})
        with pytest.raises(ValueError, match="No non-missing values"):
            SingleCategoricalImputer(column="color", strategy="least_frequent").fit(df)

    def test_constant_without_fill_value_raises_value_error(self, cat_df):
        with pytest.raises(ValueError, match="fill_value.*must be specified"):
            SingleCategoricalImputer(column="color", strategy="constant").fit(cat_df)

    def test_fit_returns_self(self, cat_df):
        imp = SingleCategoricalImputer(column="color")
        assert imp.fit(cat_df) is imp

    def test_most_frequent_picks_mode(self, cat_df):
        imp = SingleCategoricalImputer(column="color", strategy="most_frequent").fit(
            cat_df
        )
        # red: 2, blue: 2 → tied; mode() returns first alphabetically
        assert imp.impute_value in ("blue", "red")

    def test_least_frequent_picks_rarest(self):
        df = pd.DataFrame({"color": ["red", "red", "blue", None]})
        imp = SingleCategoricalImputer(column="color", strategy="least_frequent").fit(
            df
        )
        assert imp.impute_value == "blue"

    def test_constant_stores_fill_value(self, cat_df):
        imp = SingleCategoricalImputer(
            column="color", strategy="constant", fill_value="green"
        ).fit(cat_df)
        assert imp.impute_value == "green"


class TestSingleCategoricalImputerTransform:
    def test_non_dataframe_raises_type_error(self, cat_df):
        imp = SingleCategoricalImputer(column="color").fit(cat_df)
        with pytest.raises(TypeError, match="pandas DataFrame"):
            imp.transform({"color": ["a", None]})

    def test_unknown_column_in_transform_raises_value_error(self, cat_df):
        imp = SingleCategoricalImputer(column="color").fit(cat_df)
        with pytest.raises(ValueError, match="not found in the DataFrame"):
            imp.transform(cat_df.drop(columns=["color"]))

    def test_before_fit_raises_value_error(self, cat_df):
        with pytest.raises(ValueError, match="not been fitted"):
            SingleCategoricalImputer(column="color").transform(cat_df)

    def test_nulls_are_filled(self, cat_df):
        result = SingleCategoricalImputer(column="color").fit(cat_df).transform(cat_df)
        assert result["color"].isnull().sum() == 0

    def test_input_not_mutated(self, cat_df):
        null_count_before = cat_df["color"].isnull().sum()
        SingleCategoricalImputer(column="color").fit(cat_df).transform(cat_df)
        assert cat_df["color"].isnull().sum() == null_count_before

    def test_other_columns_unchanged(self, cat_df):
        result = SingleCategoricalImputer(column="color").fit(cat_df).transform(cat_df)
        pd.testing.assert_series_equal(result["other"], cat_df["other"])

    def test_constant_fills_with_specified_value(self, cat_df):
        result = (
            SingleCategoricalImputer(
                column="color", strategy="constant", fill_value="unknown"
            )
            .fit(cat_df)
            .transform(cat_df)
        )
        assert (result["color"] == "unknown").sum() == 2

    def test_fit_transform_equivalent_to_fit_then_transform(self, cat_df):
        by_steps = (
            SingleCategoricalImputer(
                column="color", strategy="constant", fill_value="x"
            )
            .fit(cat_df)
            .transform(cat_df)
        )
        by_combined = SingleCategoricalImputer(
            column="color", strategy="constant", fill_value="x"
        ).fit_transform(cat_df)
        pd.testing.assert_frame_equal(by_steps, by_combined)

    def test_no_nulls_column_unchanged(self):
        df = pd.DataFrame({"color": ["a", "b", "c"]})
        result = SingleCategoricalImputer(column="color").fit(df).transform(df)
        pd.testing.assert_series_equal(result["color"], df["color"])
