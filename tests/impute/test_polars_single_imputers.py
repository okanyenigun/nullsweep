"""Tests for Polars single imputer classes and SingleImputationPolars manager."""

import polars as pl
import pytest

from nullsweep.impute.single.polars_engine.interpolate import (
    LinearInterpolationImputerPolars,
)
from nullsweep.impute.single.polars_engine.direction import DirectionFillImputerPolars
from nullsweep.impute.single.polars_engine.continuous import SimpleImputerWrapperPolars
from nullsweep.impute.single.polars_engine.categorical import (
    SingleCategoricalImputerPolars,
)
from nullsweep.impute.single.polars_engine.manager import SingleImputationPolars


# ===========================================================================
# LinearInterpolationImputerPolars
# ===========================================================================


@pytest.fixture
def interp_df():
    return pl.DataFrame(
        {"value": [1.0, None, None, 4.0, 5.0], "other": [10, 20, 30, 40, 50]}
    )


@pytest.fixture
def fitted_interp(interp_df):
    return LinearInterpolationImputerPolars(column="value").fit(interp_df)


class TestLinearInterpolationImputerPolarsConstructor:
    def test_non_string_column_raises_type_error(self):
        with pytest.raises(TypeError, match="non-empty string"):
            LinearInterpolationImputerPolars(column=42)

    def test_empty_string_column_raises_type_error(self):
        with pytest.raises(TypeError, match="non-empty string"):
            LinearInterpolationImputerPolars(column="")

    def test_none_column_raises_type_error(self):
        with pytest.raises(TypeError, match="non-empty string"):
            LinearInterpolationImputerPolars(column=None)

    def test_non_string_method_raises_type_error(self):
        with pytest.raises(TypeError, match="`method` must be a string"):
            LinearInterpolationImputerPolars(column="value", method=1)

    def test_non_linear_method_raises_value_error(self):
        with pytest.raises(ValueError, match="linear interpolation"):
            LinearInterpolationImputerPolars(column="value", method="polynomial")

    def test_valid_defaults_accepted(self):
        LinearInterpolationImputerPolars(column="value")

    def test_extra_kwargs_accepted(self):
        LinearInterpolationImputerPolars(column="value", order=2)

    def test_is_fitted_false_initially(self):
        assert not LinearInterpolationImputerPolars(column="value").is_fitted


class TestLinearInterpolationImputerPolarsFit:
    def test_non_dataframe_raises_type_error(self):
        with pytest.raises(TypeError, match="Polars DataFrame"):
            LinearInterpolationImputerPolars(column="value").fit({"value": [1, None]})

    def test_empty_dataframe_raises_value_error(self):
        df = pl.DataFrame({"value": pl.Series([], dtype=pl.Float64)})
        with pytest.raises(ValueError, match="empty DataFrame"):
            LinearInterpolationImputerPolars(column="value").fit(df)

    def test_unknown_column_raises_value_error(self, interp_df):
        with pytest.raises(ValueError, match="not found in the DataFrame"):
            LinearInterpolationImputerPolars(column="ghost").fit(interp_df)

    def test_fit_returns_self(self, interp_df):
        imp = LinearInterpolationImputerPolars(column="value")
        assert imp.fit(interp_df) is imp

    def test_fit_sets_is_fitted(self, interp_df):
        imp = LinearInterpolationImputerPolars(column="value")
        assert not imp.is_fitted
        imp.fit(interp_df)
        assert imp.is_fitted


class TestLinearInterpolationImputerPolarsTransform:
    def test_non_dataframe_raises_type_error(self, fitted_interp):
        with pytest.raises(TypeError, match="Polars DataFrame"):
            fitted_interp.transform({"value": [1, None]})

    def test_before_fit_raises_runtime_error(self, interp_df):
        with pytest.raises(RuntimeError, match="fit"):
            LinearInterpolationImputerPolars(column="value").transform(interp_df)

    def test_unknown_column_raises_value_error(self, fitted_interp, interp_df):
        with pytest.raises(ValueError, match="not found in the DataFrame"):
            fitted_interp.transform(interp_df.drop("value"))

    def test_linear_interpolation_fills_interior_nulls(self, interp_df, fitted_interp):
        result = fitted_interp.transform(interp_df)
        assert result["value"].null_count() == 0
        assert result["value"].to_list() == pytest.approx([1.0, 2.0, 3.0, 4.0, 5.0])

    def test_forward_fill_handles_trailing_nulls(self):
        df = pl.DataFrame({"v": [1.0, 2.0, None, None]})
        result = LinearInterpolationImputerPolars(column="v").fit(df).transform(df)
        assert result["v"].null_count() == 0

    def test_backward_fill_handles_leading_nulls(self):
        df = pl.DataFrame({"v": [None, None, 3.0, 4.0]})
        result = LinearInterpolationImputerPolars(column="v").fit(df).transform(df)
        assert result["v"].null_count() == 0

    def test_other_columns_unchanged(self, interp_df, fitted_interp):
        result = fitted_interp.transform(interp_df)
        assert result["other"].to_list() == interp_df["other"].to_list()

    def test_fit_transform_equivalence(self, interp_df):
        by_steps = (
            LinearInterpolationImputerPolars(column="value")
            .fit(interp_df)
            .transform(interp_df)
        )
        by_combined = LinearInterpolationImputerPolars(column="value").fit_transform(
            interp_df
        )
        assert by_steps.equals(by_combined)

    def test_no_nulls_column_unchanged(self):
        df = pl.DataFrame({"v": [1.0, 2.0, 3.0]})
        result = LinearInterpolationImputerPolars(column="v").fit(df).transform(df)
        assert result["v"].to_list() == [1.0, 2.0, 3.0]


# ===========================================================================
# DirectionFillImputerPolars
# ===========================================================================


@pytest.fixture
def dir_df():
    return pl.DataFrame(
        {"value": [1.0, None, None, 4.0, None], "other": [10, 20, 30, 40, 50]}
    )


@pytest.fixture
def fitted_fwd(dir_df):
    return DirectionFillImputerPolars(column="value", strategy="forwardfill").fit(
        dir_df
    )


@pytest.fixture
def fitted_bwd(dir_df):
    return DirectionFillImputerPolars(column="value", strategy="backfill").fit(dir_df)


class TestDirectionFillImputerPolarsConstructor:
    def test_non_string_strategy_raises_type_error(self):
        with pytest.raises(TypeError, match="`strategy` must be a string"):
            DirectionFillImputerPolars(column="value", strategy=1)

    def test_invalid_strategy_raises_value_error(self):
        with pytest.raises(ValueError, match="'forwardfill' or 'backfill'"):
            DirectionFillImputerPolars(column="value", strategy="interpolate")

    def test_non_string_column_raises_type_error(self):
        with pytest.raises(TypeError, match="non-empty string"):
            DirectionFillImputerPolars(column=42)

    def test_empty_string_column_raises_type_error(self):
        with pytest.raises(TypeError, match="non-empty string"):
            DirectionFillImputerPolars(column="")

    @pytest.mark.parametrize("strategy", ["forwardfill", "backfill"])
    def test_valid_strategies_accepted(self, strategy):
        DirectionFillImputerPolars(column="value", strategy=strategy)

    def test_is_fitted_false_initially(self):
        assert not DirectionFillImputerPolars(column="value").is_fitted


class TestDirectionFillImputerPolarsFit:
    def test_non_dataframe_raises_type_error(self):
        with pytest.raises(TypeError, match="Polars DataFrame"):
            DirectionFillImputerPolars(column="value").fit({"value": [1, None]})

    def test_unknown_column_raises_value_error(self, dir_df):
        with pytest.raises(ValueError, match="not found in the DataFrame"):
            DirectionFillImputerPolars(column="ghost").fit(dir_df)

    def test_fit_returns_self(self, dir_df):
        imp = DirectionFillImputerPolars(column="value")
        assert imp.fit(dir_df) is imp

    def test_fit_sets_is_fitted(self, dir_df):
        imp = DirectionFillImputerPolars(column="value")
        assert not imp.is_fitted
        imp.fit(dir_df)
        assert imp.is_fitted


class TestDirectionFillImputerPolarsTransform:
    def test_non_dataframe_raises_type_error(self, fitted_fwd):
        with pytest.raises(TypeError, match="Polars DataFrame"):
            fitted_fwd.transform({"value": [1, None]})

    def test_before_fit_raises_runtime_error(self, dir_df):
        with pytest.raises(RuntimeError, match="not fitted yet"):
            DirectionFillImputerPolars(column="value").transform(dir_df)

    def test_unknown_column_raises_value_error(self, fitted_fwd, dir_df):
        with pytest.raises(ValueError, match="not found in the DataFrame"):
            fitted_fwd.transform(dir_df.drop("value"))

    def test_forward_fill_propagates_last_known_value(self, dir_df, fitted_fwd):
        result = fitted_fwd.transform(dir_df)
        # [1, None, None, 4, None] → [1, 1, 1, 4, 4]
        assert result["value"].to_list() == [1.0, 1.0, 1.0, 4.0, 4.0]

    def test_backward_fill_propagates_next_known_value(self, dir_df, fitted_bwd):
        result = fitted_bwd.transform(dir_df)
        # [1, None, None, 4, None] → [1, 4, 4, 4, None]
        assert result["value"].to_list()[:4] == [1.0, 4.0, 4.0, 4.0]
        assert result["value"].is_null()[4]

    def test_leading_null_remains_after_forward_fill(self):
        df = pl.DataFrame({"v": [None, 2.0, 3.0]})
        result = (
            DirectionFillImputerPolars(column="v", strategy="forwardfill")
            .fit(df)
            .transform(df)
        )
        assert result["v"].is_null()[0]

    def test_trailing_null_remains_after_backward_fill(self):
        df = pl.DataFrame({"v": [1.0, 2.0, None]})
        result = (
            DirectionFillImputerPolars(column="v", strategy="backfill")
            .fit(df)
            .transform(df)
        )
        assert result["v"].is_null()[2]

    def test_other_columns_unchanged(self, dir_df, fitted_fwd):
        result = fitted_fwd.transform(dir_df)
        assert result["other"].to_list() == dir_df["other"].to_list()

    def test_fit_transform_equivalence(self, dir_df):
        by_steps = (
            DirectionFillImputerPolars(column="value").fit(dir_df).transform(dir_df)
        )
        by_combined = DirectionFillImputerPolars(column="value").fit_transform(dir_df)
        assert by_steps.equals(by_combined)

    def test_no_nulls_column_unchanged(self):
        df = pl.DataFrame({"v": [1.0, 2.0, 3.0]})
        result = DirectionFillImputerPolars(column="v").fit(df).transform(df)
        assert result["v"].to_list() == [1.0, 2.0, 3.0]


# ===========================================================================
# SimpleImputerWrapperPolars
# ===========================================================================


@pytest.fixture
def cont_df():
    return pl.DataFrame(
        {"value": [1.0, None, 3.0, None, 5.0], "other": [10, 20, 30, 40, 50]}
    )


class TestSimpleImputerWrapperPolarsConstructor:
    def test_non_string_column_raises_type_error(self):
        with pytest.raises(TypeError, match="non-empty string"):
            SimpleImputerWrapperPolars(column=42)

    def test_empty_string_column_raises_type_error(self):
        with pytest.raises(TypeError, match="non-empty string"):
            SimpleImputerWrapperPolars(column="")

    def test_invalid_strategy_raises_at_init(self):
        with pytest.raises((TypeError, ValueError)):
            SimpleImputerWrapperPolars(column="value", strategy="invalid_strategy")

    def test_valid_defaults_accepted(self):
        SimpleImputerWrapperPolars(column="value")

    def test_is_fitted_false_initially(self):
        assert not SimpleImputerWrapperPolars(column="value").is_fitted


class TestSimpleImputerWrapperPolarsFit:
    def test_non_dataframe_raises_type_error(self):
        with pytest.raises(TypeError, match="Polars DataFrame"):
            SimpleImputerWrapperPolars(column="value", strategy="mean").fit(
                {"value": [1.0, None]}
            )

    def test_unknown_column_raises_value_error(self, cont_df):
        with pytest.raises(ValueError, match="not found in the DataFrame"):
            SimpleImputerWrapperPolars(column="ghost", strategy="mean").fit(cont_df)

    def test_fit_returns_self(self, cont_df):
        imp = SimpleImputerWrapperPolars(column="value", strategy="mean")
        assert imp.fit(cont_df) is imp

    def test_fit_sets_is_fitted(self, cont_df):
        imp = SimpleImputerWrapperPolars(column="value", strategy="mean")
        assert not imp.is_fitted
        imp.fit(cont_df)
        assert imp.is_fitted


class TestSimpleImputerWrapperPolarsTransform:
    def test_non_dataframe_raises_type_error(self, cont_df):
        imp = SimpleImputerWrapperPolars(column="value", strategy="mean").fit(cont_df)
        with pytest.raises(TypeError, match="Polars DataFrame"):
            imp.transform({"value": [1.0, None]})

    def test_before_fit_raises_runtime_error(self, cont_df):
        with pytest.raises(RuntimeError, match="not fitted yet"):
            SimpleImputerWrapperPolars(column="value", strategy="mean").transform(
                cont_df
            )

    def test_unknown_column_raises_value_error(self, cont_df):
        imp = SimpleImputerWrapperPolars(column="value", strategy="mean").fit(cont_df)
        with pytest.raises(ValueError, match="not found in the DataFrame"):
            imp.transform(cont_df.drop("value"))

    def test_mean_imputation_fills_nulls(self, cont_df):
        result = SimpleImputerWrapperPolars(
            column="value", strategy="mean"
        ).fit_transform(cont_df)
        assert result["value"].null_count() == 0
        assert result["value"].mean() == pytest.approx(
            cont_df["value"].drop_nulls().mean()
        )

    def test_median_imputation_fills_nulls(self, cont_df):
        result = SimpleImputerWrapperPolars(
            column="value", strategy="median"
        ).fit_transform(cont_df)
        assert result["value"].null_count() == 0

    def test_most_frequent_imputation_fills_nulls(self, cont_df):
        result = SimpleImputerWrapperPolars(
            column="value", strategy="most_frequent"
        ).fit_transform(cont_df)
        assert result["value"].null_count() == 0

    def test_constant_imputation_fills_with_value(self, cont_df):
        result = SimpleImputerWrapperPolars(
            column="value", strategy="constant", fill_value=-1.0
        ).fit_transform(cont_df)
        assert result["value"].null_count() == 0
        assert (result["value"] == -1.0).any()

    def test_other_columns_unchanged(self, cont_df):
        result = SimpleImputerWrapperPolars(
            column="value", strategy="mean"
        ).fit_transform(cont_df)
        assert result["other"].to_list() == cont_df["other"].to_list()

    def test_fit_transform_equivalence(self, cont_df):
        by_steps = (
            SimpleImputerWrapperPolars(column="value", strategy="mean")
            .fit(cont_df)
            .transform(cont_df)
        )
        by_combined = SimpleImputerWrapperPolars(
            column="value", strategy="mean"
        ).fit_transform(cont_df)
        assert by_steps.equals(by_combined)


# ===========================================================================
# SingleCategoricalImputerPolars
# ===========================================================================


@pytest.fixture
def cat_df():
    return pl.DataFrame(
        {
            "label": ["cat", "dog", "cat", None, "dog", None],
            "num": [1, 2, 3, 4, 5, 6],
        }
    )


class TestSingleCategoricalImputerPolarsConstructor:
    def test_non_string_column_raises_type_error(self):
        with pytest.raises(TypeError, match="non-empty string"):
            SingleCategoricalImputerPolars(column=42)

    def test_empty_string_column_raises_type_error(self):
        with pytest.raises(TypeError, match="non-empty string"):
            SingleCategoricalImputerPolars(column="")

    def test_non_string_strategy_raises_type_error(self):
        with pytest.raises(TypeError, match="`strategy` must be a string"):
            SingleCategoricalImputerPolars(column="label", strategy=1)

    def test_invalid_strategy_raises_value_error(self):
        with pytest.raises(ValueError, match="Strategy must be one of"):
            SingleCategoricalImputerPolars(column="label", strategy="mean")

    @pytest.mark.parametrize(
        "strategy", ["most_frequent", "constant", "least_frequent"]
    )
    def test_valid_strategies_accepted(self, strategy):
        SingleCategoricalImputerPolars(column="label", strategy=strategy)

    def test_is_fitted_false_initially(self):
        assert not SingleCategoricalImputerPolars(column="label").is_fitted


class TestSingleCategoricalImputerPolarsFit:
    def test_non_dataframe_raises_type_error(self):
        with pytest.raises(TypeError, match="Polars DataFrame"):
            SingleCategoricalImputerPolars(column="label").fit({"label": ["a", None]})

    def test_unknown_column_raises_value_error(self, cat_df):
        with pytest.raises(ValueError, match="not found in the DataFrame"):
            SingleCategoricalImputerPolars(column="ghost").fit(cat_df)

    def test_all_null_series_raises_value_error(self):
        df = pl.DataFrame({"label": pl.Series([None, None, None], dtype=pl.String)})
        with pytest.raises(ValueError, match="No non-missing values"):
            SingleCategoricalImputerPolars(column="label").fit(df)

    def test_constant_strategy_with_none_fill_value_raises(self, cat_df):
        with pytest.raises(ValueError, match="fill_value"):
            SingleCategoricalImputerPolars(column="label", strategy="constant").fit(
                cat_df
            )

    def test_fit_returns_self(self, cat_df):
        imp = SingleCategoricalImputerPolars(column="label")
        assert imp.fit(cat_df) is imp

    def test_fit_sets_is_fitted(self, cat_df):
        imp = SingleCategoricalImputerPolars(column="label")
        assert not imp.is_fitted
        imp.fit(cat_df)
        assert imp.is_fitted


class TestSingleCategoricalImputerPolarsTransform:
    def test_non_dataframe_raises_type_error(self, cat_df):
        imp = SingleCategoricalImputerPolars(column="label").fit(cat_df)
        with pytest.raises(TypeError, match="Polars DataFrame"):
            imp.transform({"label": ["a", None]})

    def test_before_fit_raises_runtime_error(self, cat_df):
        with pytest.raises(RuntimeError, match="not been fitted"):
            SingleCategoricalImputerPolars(column="label").transform(cat_df)

    def test_unknown_column_raises_value_error(self, cat_df):
        imp = SingleCategoricalImputerPolars(column="label").fit(cat_df)
        with pytest.raises(ValueError, match="not found in the DataFrame"):
            imp.transform(cat_df.drop("label"))

    def test_most_frequent_fills_with_mode(self, cat_df):
        result = SingleCategoricalImputerPolars(column="label").fit_transform(cat_df)
        assert result["label"].null_count() == 0
        assert (
            result["label"][3] == "cat"
        )  # "cat" appears twice, "dog" twice — tie; "cat" wins lexicographically

    def test_constant_fills_with_specified_value(self, cat_df):
        result = SingleCategoricalImputerPolars(
            column="label", strategy="constant", fill_value="unknown"
        ).fit_transform(cat_df)
        assert result["label"].null_count() == 0
        assert (result["label"] == "unknown").any()

    def test_least_frequent_fills_with_least_common(self):
        df = pl.DataFrame({"label": ["cat", "cat", "cat", "dog", None]})
        result = SingleCategoricalImputerPolars(
            column="label", strategy="least_frequent"
        ).fit_transform(df)
        assert result["label"].null_count() == 0
        assert result["label"][4] == "dog"

    def test_other_columns_unchanged(self, cat_df):
        result = SingleCategoricalImputerPolars(column="label").fit_transform(cat_df)
        assert result["num"].to_list() == cat_df["num"].to_list()

    def test_fit_transform_equivalence(self, cat_df):
        by_steps = (
            SingleCategoricalImputerPolars(column="label").fit(cat_df).transform(cat_df)
        )
        by_combined = SingleCategoricalImputerPolars(column="label").fit_transform(
            cat_df
        )
        assert by_steps.equals(by_combined)


# ===========================================================================
# SingleImputationPolars
# ===========================================================================


@pytest.fixture
def mgr_df():
    return pl.DataFrame(
        {
            "num": [1.0, None, 3.0, None, 5.0],
            "cat": ["a", None, "a", "b", None],
            "clean": [1.0, 2.0, 3.0, 4.0, 5.0],
        }
    )


class TestSingleImputationPolarsConstructor:
    def test_non_string_strategy_raises_type_error(self):
        with pytest.raises(TypeError, match="`impute_strategy` must be a string"):
            SingleImputationPolars(impute_strategy=1)

    def test_invalid_strategy_raises_value_error(self):
        with pytest.raises(ValueError, match="`impute_strategy` must be one of"):
            SingleImputationPolars(impute_strategy="unknown_strategy")

    def test_non_dict_strategy_params_raises_type_error(self):
        with pytest.raises(TypeError, match="`strategy_params` must be a dict or None"):
            SingleImputationPolars(impute_strategy="mean", strategy_params="bad")

    def test_non_callable_strategy_decider_raises_type_error(self):
        with pytest.raises(TypeError, match="`strategy_decider` must be callable"):
            SingleImputationPolars(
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
        SingleImputationPolars(impute_strategy=strategy)

    def test_none_strategy_params_accepted(self):
        SingleImputationPolars(impute_strategy="mean", strategy_params=None)

    def test_dict_strategy_params_accepted(self):
        SingleImputationPolars(impute_strategy="mean", strategy_params={"key": "val"})


class TestSingleImputationPolarsFit:
    def test_non_dataframe_raises_type_error(self):
        with pytest.raises(TypeError, match="Polars DataFrame"):
            SingleImputationPolars(impute_strategy="mean").fit({"num": [1, None]})

    def test_string_column_not_in_df_raises_value_error(self, mgr_df):
        with pytest.raises(ValueError, match="not found in the DataFrame"):
            SingleImputationPolars(impute_strategy="mean", column="ghost").fit(mgr_df)

    def test_iterable_with_unknown_column_raises_value_error(self, mgr_df):
        with pytest.raises(ValueError, match="not found in the DataFrame"):
            SingleImputationPolars(impute_strategy="mean", column=["num", "ghost"]).fit(
                mgr_df
            )

    def test_iterable_with_no_missing_raises_value_error(self, mgr_df):
        with pytest.raises(
            ValueError, match="None of the specified columns have missing values"
        ):
            SingleImputationPolars(impute_strategy="mean", column=["clean"]).fit(mgr_df)

    def test_none_column_skips_clean_columns(self, mgr_df):
        mgr = SingleImputationPolars(impute_strategy="most_frequent").fit(mgr_df)
        assert "clean" not in mgr.target_columns

    def test_none_column_selects_all_missing(self, mgr_df):
        mgr = SingleImputationPolars(impute_strategy="most_frequent").fit(mgr_df)
        assert "num" in mgr.target_columns
        assert "cat" in mgr.target_columns

    def test_fit_returns_self(self, mgr_df):
        mgr = SingleImputationPolars(impute_strategy="mean", column="num")
        assert mgr.fit(mgr_df) is mgr


class TestSingleImputationPolarsTransform:
    def test_non_dataframe_raises_type_error(self, mgr_df):
        mgr = SingleImputationPolars(impute_strategy="mean", column="num").fit(mgr_df)
        with pytest.raises(TypeError, match="Polars DataFrame"):
            mgr.transform({"num": [1, None]})

    def test_before_fit_raises_runtime_error(self, mgr_df):
        mgr = SingleImputationPolars(impute_strategy="mean", column="num")
        with pytest.raises(RuntimeError, match="not fitted yet"):
            mgr.transform(mgr_df)

    def test_mean_imputation(self, mgr_df):
        result = SingleImputationPolars(
            impute_strategy="mean", column="num"
        ).fit_transform(mgr_df)
        assert result["num"].null_count() == 0

    def test_median_imputation(self, mgr_df):
        result = SingleImputationPolars(
            impute_strategy="median", column="num"
        ).fit_transform(mgr_df)
        assert result["num"].null_count() == 0

    def test_most_frequent_imputation_categorical(self, mgr_df):
        result = SingleImputationPolars(
            impute_strategy="most_frequent", column="cat"
        ).fit_transform(mgr_df)
        assert result["cat"].null_count() == 0

    def test_constant_imputation(self, mgr_df):
        result = SingleImputationPolars(
            impute_strategy="constant", column="num", fill_value=-1.0
        ).fit_transform(mgr_df)
        assert result["num"].null_count() == 0
        assert (result["num"] == -1.0).any()

    def test_forwardfill_imputation(self, mgr_df):
        result = SingleImputationPolars(
            impute_strategy="forwardfill", column="num"
        ).fit_transform(mgr_df)
        assert result["num"][1] == pytest.approx(1.0)

    def test_backfill_imputation(self, mgr_df):
        result = SingleImputationPolars(
            impute_strategy="backfill", column="num"
        ).fit_transform(mgr_df)
        assert result["num"][1] == pytest.approx(3.0)

    def test_interpolate_imputation(self, mgr_df):
        result = SingleImputationPolars(
            impute_strategy="interpolate", column="num"
        ).fit_transform(mgr_df)
        assert result["num"].null_count() == 0

    def test_auto_strategy_selects_sensibly(self, mgr_df):
        result = SingleImputationPolars(
            impute_strategy="auto", column="num"
        ).fit_transform(mgr_df)
        assert result["num"].null_count() == 0

    def test_multiple_columns_via_iterable(self, mgr_df):
        result = SingleImputationPolars(
            impute_strategy="most_frequent", column=["num", "cat"]
        ).fit_transform(mgr_df)
        assert result["num"].null_count() == 0
        assert result["cat"].null_count() == 0

    def test_fit_transform_equivalence(self, mgr_df):
        by_steps = (
            SingleImputationPolars(impute_strategy="mean", column="num")
            .fit(mgr_df)
            .transform(mgr_df)
        )
        by_combined = SingleImputationPolars(
            impute_strategy="mean", column="num"
        ).fit_transform(mgr_df)
        assert by_steps.equals(by_combined)

    def test_invalid_strategy_for_feature_type_raises_value_error(self, mgr_df):
        with pytest.raises(ValueError, match="Invalid imputation strategy"):
            SingleImputationPolars(impute_strategy="mean", column="cat").fit_transform(
                mgr_df
            )

    def test_unimputed_columns_unchanged(self, mgr_df):
        result = SingleImputationPolars(
            impute_strategy="mean", column="num"
        ).fit_transform(mgr_df)
        assert result["clean"].to_list() == mgr_df["clean"].to_list()
        assert result["cat"].to_list() == mgr_df["cat"].to_list()
