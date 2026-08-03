"""Tests for DirectionFillImputer and SingleImputationStrategyDecider, including edge cases."""

import pandas as pd
import numpy as np
import pytest

from nullsweep.impute.single.pandas_engine.direction import DirectionFillImputer
from nullsweep.impute.single.pandas_engine.decision import (
    SingleImputationStrategyDecider,
)


# ===========================================================================
# DirectionFillImputer
# ===========================================================================


@pytest.fixture
def dir_df():
    return pd.DataFrame(
        {
            "value": [1.0, None, None, 4.0, None],
            "other": [10, 20, 30, 40, 50],
        }
    )


@pytest.fixture
def fitted_fwd(dir_df):
    return DirectionFillImputer(column="value", strategy="forwardfill").fit(dir_df)


@pytest.fixture
def fitted_bwd(dir_df):
    return DirectionFillImputer(column="value", strategy="backfill").fit(dir_df)


class TestDirectionFillImputerConstructor:
    def test_non_string_strategy_raises_type_error(self):
        with pytest.raises(TypeError, match="strategy.*must be a string"):
            DirectionFillImputer(column="value", strategy=1)

    def test_invalid_strategy_raises_value_error(self):
        with pytest.raises(ValueError, match="'forwardfill' or 'backfill'"):
            DirectionFillImputer(column="value", strategy="interpolate")

    def test_non_string_column_raises_type_error(self):
        with pytest.raises(TypeError, match="non-empty string"):
            DirectionFillImputer(column=42)

    def test_empty_string_column_raises_type_error(self):
        with pytest.raises(TypeError, match="non-empty string"):
            DirectionFillImputer(column="")

    @pytest.mark.parametrize("strategy", ["forwardfill", "backfill"])
    def test_valid_strategies_accepted(self, strategy):
        DirectionFillImputer(column="value", strategy=strategy)  # must not raise


class TestDirectionFillImputerFit:
    def test_non_dataframe_raises_type_error(self):
        with pytest.raises(TypeError, match="pandas DataFrame"):
            DirectionFillImputer(column="value").fit({"value": [1, None]})

    def test_unknown_column_raises_value_error(self, dir_df):
        with pytest.raises(ValueError, match="not found in the DataFrame"):
            DirectionFillImputer(column="ghost").fit(dir_df)

    def test_fit_returns_self(self, dir_df):
        imp = DirectionFillImputer(column="value")
        assert imp.fit(dir_df) is imp

    def test_fit_sets_is_fitted(self, dir_df):
        imp = DirectionFillImputer(column="value")
        assert not imp.is_fitted
        imp.fit(dir_df)
        assert imp.is_fitted


class TestDirectionFillImputerTransform:
    def test_non_dataframe_raises_type_error(self, fitted_fwd):
        with pytest.raises(TypeError, match="pandas DataFrame"):
            fitted_fwd.transform({"value": [1, None]})

    def test_before_fit_raises_runtime_error(self, dir_df):
        with pytest.raises(RuntimeError, match="not fitted yet"):
            DirectionFillImputer(column="value").transform(dir_df)

    def test_unknown_column_in_transform_raises_value_error(self, dir_df, fitted_fwd):
        with pytest.raises(ValueError, match="not found in the DataFrame"):
            fitted_fwd.transform(dir_df.drop(columns=["value"]))

    def test_forward_fill_propagates_last_known_value(self, dir_df, fitted_fwd):
        result = fitted_fwd.transform(dir_df)
        # [1, None, None, 4, None] → [1, 1, 1, 4, 4]
        assert result["value"].tolist() == [1.0, 1.0, 1.0, 4.0, 4.0]

    def test_backward_fill_propagates_next_known_value(self, dir_df, fitted_bwd):
        result = fitted_bwd.transform(dir_df)
        # [1, None, None, 4, None] → [1, 4, 4, 4, NaN]
        assert result["value"].tolist()[:4] == [1.0, 4.0, 4.0, 4.0]
        assert pd.isna(result["value"].iloc[4])

    def test_leading_null_remains_after_forward_fill(self):
        df = pd.DataFrame({"v": [None, 2.0, 3.0]})
        result = (
            DirectionFillImputer(column="v", strategy="forwardfill")
            .fit(df)
            .transform(df)
        )
        assert pd.isna(result["v"].iloc[0])

    def test_trailing_null_remains_after_backward_fill(self):
        df = pd.DataFrame({"v": [1.0, 2.0, None]})
        result = (
            DirectionFillImputer(column="v", strategy="backfill").fit(df).transform(df)
        )
        assert pd.isna(result["v"].iloc[2])

    def test_input_not_mutated(self, dir_df, fitted_fwd):
        null_count_before = dir_df["value"].isnull().sum()
        fitted_fwd.transform(dir_df)
        assert dir_df["value"].isnull().sum() == null_count_before

    def test_other_columns_unchanged(self, dir_df, fitted_fwd):
        result = fitted_fwd.transform(dir_df)
        pd.testing.assert_series_equal(result["other"], dir_df["other"])

    def test_fit_transform_equivalence(self, dir_df):
        by_steps = DirectionFillImputer(column="value").fit(dir_df).transform(dir_df)
        by_combined = DirectionFillImputer(column="value").fit_transform(dir_df)
        pd.testing.assert_frame_equal(by_steps, by_combined)

    def test_no_nulls_column_unchanged(self):
        df = pd.DataFrame({"v": [1.0, 2.0, 3.0]})
        result = DirectionFillImputer(column="v").fit(df).transform(df)
        pd.testing.assert_series_equal(result["v"], df["v"])


# ===========================================================================
# SingleImputationStrategyDecider
# ===========================================================================


class TestSingleImputationStrategyDeciderConstructor:
    def test_non_dict_thresholds_raises_type_error(self):
        with pytest.raises(TypeError, match="'thresholds' must be a dict"):
            SingleImputationStrategyDecider(thresholds="high")

    def test_missing_threshold_key_raises_value_error(self):
        with pytest.raises(ValueError, match="missing required key"):
            SingleImputationStrategyDecider(
                thresholds={"skewness": 0.5}
            )  # missing "sporadic"

    def test_both_threshold_keys_accepted(self):
        SingleImputationStrategyDecider(thresholds={"skewness": 0.3, "sporadic": 0.1})

    def test_non_bool_allow_ordered_interpolation_raises_type_error(self):
        with pytest.raises(
            TypeError, match="allow_ordered_interpolation.*must be a bool"
        ):
            SingleImputationStrategyDecider(allow_ordered_interpolation="yes")

    def test_non_bool_detect_numeric_categorical_raises_type_error(self):
        with pytest.raises(
            TypeError, match="detect_numeric_categorical.*must be a bool"
        ):
            SingleImputationStrategyDecider(detect_numeric_categorical=1)

    def test_zero_categorical_max_cardinality_raises_value_error(self):
        with pytest.raises(
            ValueError, match="categorical_max_cardinality.*positive integer"
        ):
            SingleImputationStrategyDecider(categorical_max_cardinality=0)

    def test_bool_categorical_max_cardinality_raises_value_error(self):
        with pytest.raises(
            ValueError, match="categorical_max_cardinality.*positive integer"
        ):
            SingleImputationStrategyDecider(categorical_max_cardinality=True)

    def test_zero_categorical_min_samples_raises_value_error(self):
        with pytest.raises(
            ValueError, match="categorical_min_samples.*positive integer"
        ):
            SingleImputationStrategyDecider(categorical_min_samples=0)

    @pytest.mark.parametrize("bad", [0.0, 1.5, -0.1])
    def test_invalid_categorical_unique_ratio_raises_value_error(self, bad):
        with pytest.raises(ValueError, match="categorical_unique_ratio.*float"):
            SingleImputationStrategyDecider(categorical_unique_ratio=bad)

    def test_valid_defaults_accepted(self):
        SingleImputationStrategyDecider()  # must not raise

    def test_custom_valid_params_accepted(self):
        SingleImputationStrategyDecider(
            thresholds={"skewness": 0.3, "sporadic": 0.1},
            allow_ordered_interpolation=True,
            detect_numeric_categorical=False,
            categorical_max_cardinality=10,
            categorical_min_samples=5,
            categorical_unique_ratio=0.3,
        )


class TestDecideImputationStrategy:
    @pytest.fixture
    def decider(self):
        return SingleImputationStrategyDecider(categorical_min_samples=3)

    def test_non_series_raises_type_error(self, decider):
        with pytest.raises(TypeError, match="pandas Series"):
            decider.decide_imputation_strategy([1, 2, None])

    def test_symmetric_numeric_returns_mean(self, decider):
        # Near-zero skewness → mean
        s = pd.Series([1.0, 2.0, 3.0, 4.0, 5.0, None])
        assert decider.decide_imputation_strategy(s) == "mean"

    def test_skewed_numeric_returns_median(self, decider):
        # Non-integer floats bypass the discrete-categorical heuristic;
        # high positive skewness → median.
        s = pd.Series([1.1, 1.2, 1.3, 1.4, 100.5, None])
        assert decider.decide_imputation_strategy(s) == "median"

    def test_string_series_returns_most_frequent(self, decider):
        s = pd.Series(["cat", "dog", "cat", None])
        assert decider.decide_imputation_strategy(s) == "most_frequent"

    def test_datetime_index_series_returns_interpolate(self, decider):
        # 1/7 ≈ 14.3% missing < 20% sporadic threshold → interpolate path taken.
        idx = pd.date_range("2023-01-01", periods=7, freq="D")
        s = pd.Series([1.0, None, 3.0, 4.0, 5.0, 6.0, 7.0], index=idx)
        assert decider.decide_imputation_strategy(s) == "interpolate"

    def test_integer_coded_column_returns_most_frequent(self):
        # Small cardinality integers with enough samples → treated as categorical
        decider = SingleImputationStrategyDecider(categorical_min_samples=3)
        s = pd.Series(
            [
                0,
                1,
                2,
                0,
                1,
                2,
                0,
                1,
                2,
                0,
                1,
                2,
                0,
                1,
                2,
                0,
                1,
                2,
                0,
                1,
                2,
                0,
                1,
                2,
                0,
                1,
                2,
                None,
            ]
        )
        assert decider.decide_imputation_strategy(s) == "most_frequent"

    def test_detect_numeric_categorical_false_skips_heuristic(self):
        decider = SingleImputationStrategyDecider(
            detect_numeric_categorical=False,
            categorical_min_samples=3,
        )
        # Same integer-coded series — with heuristic off it goes through continuous path
        s = pd.Series(
            [
                0,
                1,
                2,
                0,
                1,
                2,
                0,
                1,
                2,
                0,
                1,
                2,
                0,
                1,
                2,
                0,
                1,
                2,
                0,
                1,
                2,
                0,
                1,
                2,
                0,
                1,
                2,
                None,
            ]
        )
        result = decider.decide_imputation_strategy(s)
        assert result in ("mean", "median")  # continuous path taken

    def test_custom_skewness_threshold_changes_decision(self):
        # Very high threshold makes every series appear symmetric → mean.
        # Use non-integer floats to avoid the discrete-categorical heuristic.
        decider = SingleImputationStrategyDecider(
            thresholds={"skewness": 99.0, "sporadic": 0.2},
            categorical_min_samples=3,
        )
        s = pd.Series([1.1, 1.2, 1.3, 1.4, 100.5, None])
        assert decider.decide_imputation_strategy(s) == "mean"

    def test_allow_ordered_interpolation_enables_interpolate_on_monotonic_index(self):
        decider = SingleImputationStrategyDecider(
            allow_ordered_interpolation=True,
            categorical_min_samples=3,
        )
        # 1/6 ≈ 16.7% missing < 20% sporadic threshold; monotonic integer index → interpolate.
        s = pd.Series([1.0, None, 3.0, 4.0, 5.0, 6.0], index=[0, 1, 2, 3, 4, 5])
        assert decider.decide_imputation_strategy(s) == "interpolate"
