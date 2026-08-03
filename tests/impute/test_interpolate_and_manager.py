"""Tests for LinearInterpolationImputerPandas and SingleImputationPandas."""

import pandas as pd
import numpy as np
import pytest

from nullsweep.impute.single.pandas_engine.interpolate import (
    LinearInterpolationImputerPandas,
)
from nullsweep.impute.single.pandas_engine.manager import SingleImputationPandas


# ===========================================================================
# LinearInterpolationImputerPandas
# ===========================================================================


@pytest.fixture
def interp_df():
    return pd.DataFrame(
        {
            "value": [1.0, None, None, 4.0, 5.0],
            "other": [10, 20, 30, 40, 50],
        }
    )


@pytest.fixture
def fitted_interp(interp_df):
    return LinearInterpolationImputerPandas(column="value").fit(interp_df)


class TestLinearInterpolationImputerPandasConstructor:
    def test_non_string_column_raises_type_error(self):
        with pytest.raises(TypeError, match="non-empty string"):
            LinearInterpolationImputerPandas(column=42)

    def test_empty_string_column_raises_type_error(self):
        with pytest.raises(TypeError, match="non-empty string"):
            LinearInterpolationImputerPandas(column="")

    def test_none_column_raises_type_error(self):
        with pytest.raises(TypeError, match="non-empty string"):
            LinearInterpolationImputerPandas(column=None)

    def test_non_string_method_raises_type_error(self):
        with pytest.raises(TypeError, match="`method` must be a string"):
            LinearInterpolationImputerPandas(column="value", method=1)

    def test_valid_defaults_accepted(self):
        LinearInterpolationImputerPandas(column="value")

    def test_custom_method_accepted(self):
        LinearInterpolationImputerPandas(column="value", method="polynomial")

    def test_extra_kwargs_accepted(self):
        LinearInterpolationImputerPandas(column="value", order=2)


class TestLinearInterpolationImputerPandasFit:
    def test_non_dataframe_raises_type_error(self):
        with pytest.raises(TypeError, match="pandas DataFrame"):
            LinearInterpolationImputerPandas(column="value").fit({"value": [1, None]})

    def test_empty_dataframe_raises_value_error(self):
        with pytest.raises(ValueError, match="empty DataFrame"):
            LinearInterpolationImputerPandas(column="value").fit(
                pd.DataFrame({"value": []})
            )

    def test_unknown_column_raises_value_error(self, interp_df):
        with pytest.raises(ValueError, match="not found in the DataFrame"):
            LinearInterpolationImputerPandas(column="ghost").fit(interp_df)

    def test_fit_returns_self(self, interp_df):
        imp = LinearInterpolationImputerPandas(column="value")
        assert imp.fit(interp_df) is imp

    def test_fit_sets_is_fitted(self, interp_df):
        imp = LinearInterpolationImputerPandas(column="value")
        assert not imp.is_fitted
        imp.fit(interp_df)
        assert imp.is_fitted


class TestLinearInterpolationImputerPandasTransform:
    def test_non_dataframe_raises_type_error(self, fitted_interp):
        with pytest.raises(TypeError, match="pandas DataFrame"):
            fitted_interp.transform({"value": [1, None]})

    def test_before_fit_raises_runtime_error(self, interp_df):
        with pytest.raises(RuntimeError, match="not fitted yet"):
            LinearInterpolationImputerPandas(column="value").transform(interp_df)

    def test_unknown_column_in_transform_raises_value_error(
        self, fitted_interp, interp_df
    ):
        with pytest.raises(ValueError, match="not found in the DataFrame"):
            fitted_interp.transform(interp_df.drop(columns=["value"]))

    def test_linear_interpolation_fills_interior_nulls(self, interp_df, fitted_interp):
        result = fitted_interp.transform(interp_df)
        # [1, None, None, 4, 5] → [1, 2, 3, 4, 5] with linear interpolation
        assert result["value"].isnull().sum() == 0
        assert result["value"].tolist() == pytest.approx([1.0, 2.0, 3.0, 4.0, 5.0])

    def test_limit_direction_both_fills_leading_nulls(self):
        df = pd.DataFrame({"v": [None, None, 3.0, 4.0]})
        result = LinearInterpolationImputerPandas(column="v").fit(df).transform(df)
        assert not result["v"].isnull().any()

    def test_limit_direction_both_fills_trailing_nulls(self):
        df = pd.DataFrame({"v": [1.0, 2.0, None, None]})
        result = LinearInterpolationImputerPandas(column="v").fit(df).transform(df)
        assert not result["v"].isnull().any()

    def test_input_not_mutated(self, interp_df, fitted_interp):
        null_count_before = interp_df["value"].isnull().sum()
        fitted_interp.transform(interp_df)
        assert interp_df["value"].isnull().sum() == null_count_before

    def test_other_columns_unchanged(self, interp_df, fitted_interp):
        result = fitted_interp.transform(interp_df)
        pd.testing.assert_series_equal(result["other"], interp_df["other"])

    def test_fit_transform_equivalence(self, interp_df):
        by_steps = (
            LinearInterpolationImputerPandas(column="value")
            .fit(interp_df)
            .transform(interp_df)
        )
        by_combined = LinearInterpolationImputerPandas(column="value").fit_transform(
            interp_df
        )
        pd.testing.assert_frame_equal(by_steps, by_combined)

    def test_no_nulls_column_unchanged(self):
        df = pd.DataFrame({"v": [1.0, 2.0, 3.0]})
        result = LinearInterpolationImputerPandas(column="v").fit(df).transform(df)
        pd.testing.assert_series_equal(result["v"], df["v"])


# ===========================================================================
# SingleImputationPandas
# ===========================================================================


@pytest.fixture
def mgr_df():
    return pd.DataFrame(
        {
            "num": [1.0, None, 3.0, None, 5.0],
            "cat": ["a", None, "a", "b", None],
            "clean": [1.0, 2.0, 3.0, 4.0, 5.0],
        }
    )


class TestSingleImputationPandasConstructor:
    def test_non_string_strategy_raises_type_error(self):
        with pytest.raises(TypeError, match="`impute_strategy` must be a string"):
            SingleImputationPandas(impute_strategy=1)

    def test_invalid_strategy_raises_value_error(self):
        with pytest.raises(ValueError, match="`impute_strategy` must be one of"):
            SingleImputationPandas(impute_strategy="unknown_strategy")

    def test_non_dict_strategy_params_raises_type_error(self):
        with pytest.raises(TypeError, match="`strategy_params` must be a dict or None"):
            SingleImputationPandas(impute_strategy="mean", strategy_params="bad")

    def test_non_callable_strategy_decider_raises_type_error(self):
        with pytest.raises(TypeError, match="`strategy_decider` must be callable"):
            SingleImputationPandas(
                impute_strategy="mean", strategy_decider="not_callable"
            )

    @pytest.mark.parametrize(
        "strategy",
        [
            "auto",
            "mean",
            "median",
            "most_frequent",
            "constant",
            "interpolate",
            "backfill",
            "forwardfill",
            "least_frequent",
        ],
    )
    def test_all_valid_strategies_accepted(self, strategy):
        SingleImputationPandas(impute_strategy=strategy)

    def test_none_strategy_params_accepted(self):
        SingleImputationPandas(impute_strategy="mean", strategy_params=None)

    def test_dict_strategy_params_accepted(self):
        SingleImputationPandas(impute_strategy="mean", strategy_params={"key": "val"})


class TestSingleImputationPandasFit:
    def test_non_dataframe_raises_type_error(self):
        with pytest.raises(TypeError, match="pandas DataFrame"):
            SingleImputationPandas(impute_strategy="mean").fit({"num": [1, None]})

    def test_string_column_not_in_df_raises_value_error(self, mgr_df):
        with pytest.raises(ValueError, match="not found in the DataFrame"):
            SingleImputationPandas(impute_strategy="mean", column="ghost").fit(mgr_df)

    def test_iterable_with_unknown_column_raises_value_error(self, mgr_df):
        with pytest.raises(ValueError, match="not found in the DataFrame"):
            SingleImputationPandas(impute_strategy="mean", column=["num", "ghost"]).fit(
                mgr_df
            )

    def test_iterable_with_no_missing_raises_value_error(self, mgr_df):
        with pytest.raises(
            ValueError, match="None of the specified columns have missing values"
        ):
            SingleImputationPandas(impute_strategy="mean", column=["clean"]).fit(mgr_df)

    def test_none_column_skips_clean_columns(self, mgr_df):
        mgr = SingleImputationPandas(impute_strategy="most_frequent").fit(mgr_df)
        assert "clean" not in mgr.target_columns

    def test_none_column_selects_all_missing(self, mgr_df):
        mgr = SingleImputationPandas(impute_strategy="most_frequent").fit(mgr_df)
        assert "num" in mgr.target_columns
        assert "cat" in mgr.target_columns

    def test_fit_returns_self(self, mgr_df):
        mgr = SingleImputationPandas(impute_strategy="mean", column="num")
        assert mgr.fit(mgr_df) is mgr


class TestSingleImputationPandasTransform:
    def test_non_dataframe_raises_type_error(self, mgr_df):
        mgr = SingleImputationPandas(impute_strategy="mean", column="num").fit(mgr_df)
        with pytest.raises(TypeError, match="pandas DataFrame"):
            mgr.transform({"num": [1, None]})

    def test_before_fit_raises_runtime_error(self, mgr_df):
        mgr = SingleImputationPandas(impute_strategy="mean", column="num")
        with pytest.raises(RuntimeError, match="not fitted yet"):
            mgr.transform(mgr_df)

    def test_mean_imputation(self, mgr_df):
        result = SingleImputationPandas(
            impute_strategy="mean", column="num"
        ).fit_transform(mgr_df)
        assert not result["num"].isnull().any()
        assert result["num"].mean() == pytest.approx(mgr_df["num"].mean())

    def test_median_imputation(self, mgr_df):
        result = SingleImputationPandas(
            impute_strategy="median", column="num"
        ).fit_transform(mgr_df)
        assert not result["num"].isnull().any()

    def test_most_frequent_imputation_categorical(self, mgr_df):
        result = SingleImputationPandas(
            impute_strategy="most_frequent", column="cat"
        ).fit_transform(mgr_df)
        assert not result["cat"].isnull().any()
        assert result["cat"].iloc[1] == "a"  # "a" is the mode

    def test_constant_imputation(self, mgr_df):
        result = SingleImputationPandas(
            impute_strategy="constant", column="num", fill_value=-1.0
        ).fit_transform(mgr_df)
        assert not result["num"].isnull().any()
        assert (result["num"] == -1.0).any()

    def test_forwardfill_imputation(self, mgr_df):
        result = SingleImputationPandas(
            impute_strategy="forwardfill", column="num"
        ).fit_transform(mgr_df)
        # Leading NaN at index 1 filled from index 0 (value 1.0)
        assert result["num"].iloc[1] == pytest.approx(1.0)

    def test_backfill_imputation(self, mgr_df):
        result = SingleImputationPandas(
            impute_strategy="backfill", column="num"
        ).fit_transform(mgr_df)
        assert result["num"].iloc[1] == pytest.approx(3.0)

    def test_interpolate_imputation(self, mgr_df):
        result = SingleImputationPandas(
            impute_strategy="interpolate", column="num"
        ).fit_transform(mgr_df)
        assert not result["num"].isnull().any()

    def test_auto_strategy_selects_sensibly(self, mgr_df):
        result = SingleImputationPandas(
            impute_strategy="auto", column="num"
        ).fit_transform(mgr_df)
        assert not result["num"].isnull().any()

    def test_multiple_columns_via_iterable(self, mgr_df):
        result = SingleImputationPandas(
            impute_strategy="most_frequent", column=["num", "cat"]
        ).fit_transform(mgr_df)
        assert not result["num"].isnull().any()
        assert not result["cat"].isnull().any()

    def test_fit_transform_equivalence(self, mgr_df):
        by_steps = (
            SingleImputationPandas(impute_strategy="mean", column="num")
            .fit(mgr_df)
            .transform(mgr_df)
        )
        by_combined = SingleImputationPandas(
            impute_strategy="mean", column="num"
        ).fit_transform(mgr_df)
        pd.testing.assert_frame_equal(by_steps, by_combined)

    def test_invalid_strategy_for_feature_type_raises_value_error(self, mgr_df):
        # "mean" is only valid for continuous features, not categorical
        with pytest.raises(ValueError, match="Invalid imputation strategy"):
            SingleImputationPandas(impute_strategy="mean", column="cat").fit_transform(
                mgr_df
            )

    def test_unimputed_columns_unchanged(self, mgr_df):
        result = SingleImputationPandas(
            impute_strategy="mean", column="num"
        ).fit_transform(mgr_df)
        pd.testing.assert_series_equal(result["clean"], mgr_df["clean"])
        pd.testing.assert_series_equal(result["cat"], mgr_df["cat"])
