"""Tests for PolarsImputer — including edge cases for all strategies."""

import pytest
import polars as pl

from nullsweep.implementations.polars_simple_imputer import PolarsImputer


# ---------------------------------------------------------------------------
# __init__ validation
# ---------------------------------------------------------------------------


class TestConstructor:
    def test_non_string_strategy_raises_type_error(self):
        with pytest.raises(TypeError, match="strategy.*must be a string"):
            PolarsImputer(strategy=1)

    def test_invalid_strategy_string_raises_value_error(self):
        with pytest.raises(ValueError, match="Invalid strategy"):
            PolarsImputer(strategy="interpolate")

    @pytest.mark.parametrize(
        "strategy", ["mean", "median", "most_frequent", "constant"]
    )
    def test_all_valid_strategies_accepted(self, strategy):
        PolarsImputer(strategy=strategy)  # must not raise

    @pytest.mark.parametrize("bad", [[1, 2], {"a": 1}, (1,)])
    def test_invalid_fill_value_type_raises_type_error(self, bad):
        with pytest.raises(TypeError, match="fill_value.*must be"):
            PolarsImputer(strategy="constant", fill_value=bad)

    @pytest.mark.parametrize("ok", [0, 1.5, "text", None])
    def test_valid_fill_values_accepted(self, ok):
        PolarsImputer(strategy="constant", fill_value=ok)  # must not raise


# ---------------------------------------------------------------------------
# fit — type and state guards
# ---------------------------------------------------------------------------


class TestFitGuards:
    def test_non_series_raises_type_error(self):
        with pytest.raises(TypeError, match="Polars Series"):
            PolarsImputer(strategy="mean").fit([1.0, 2.0, None])

    def test_mean_on_string_series_raises_type_error(self):
        with pytest.raises(TypeError, match="numeric"):
            PolarsImputer(strategy="mean").fit(pl.Series(["a", "b"]))

    def test_median_on_string_series_raises_type_error(self):
        with pytest.raises(TypeError, match="numeric"):
            PolarsImputer(strategy="median").fit(pl.Series(["a", "b"]))

    def test_constant_without_fill_value_raises_value_error(self):
        with pytest.raises(ValueError, match="fill_value must be provided"):
            PolarsImputer(strategy="constant").fit(pl.Series([1.0, None]))

    def test_fit_returns_self(self):
        imputer = PolarsImputer(strategy="mean")
        s = pl.Series([1.0, 2.0])
        assert imputer.fit(s) is imputer

    def test_fit_sets_fitted_flag(self):
        imputer = PolarsImputer(strategy="mean")
        assert not imputer._fitted
        imputer.fit(pl.Series([1.0, 2.0]))
        assert imputer._fitted


# ---------------------------------------------------------------------------
# fit — imputation value computation
# ---------------------------------------------------------------------------


class TestFitComputation:
    def test_mean_ignores_nulls(self):
        # mean([1, 3]) == 2.0; the null is excluded
        imputer = PolarsImputer(strategy="mean").fit(pl.Series([1.0, None, 3.0]))
        assert imputer.imputation_value == pytest.approx(2.0)

    def test_median_ignores_nulls(self):
        # median([1, 2, 3, 4]) == 2.5
        imputer = PolarsImputer(strategy="median").fit(
            pl.Series([1.0, 2.0, 3.0, 4.0, None])
        )
        assert imputer.imputation_value == pytest.approx(2.5)

    def test_most_frequent_picks_mode(self):
        imputer = PolarsImputer(strategy="most_frequent").fit(
            pl.Series([1, 2, 2, 3, None])
        )
        assert imputer.imputation_value == 2

    def test_most_frequent_tie_breaks_to_smallest(self):
        # 1 and 2 both appear once → smallest wins
        imputer = PolarsImputer(strategy="most_frequent").fit(pl.Series([1, 2, None]))
        assert imputer.imputation_value == 1

    def test_most_frequent_on_string_series(self):
        imputer = PolarsImputer(strategy="most_frequent").fit(
            pl.Series(["cat", "dog", "cat", None])
        )
        assert imputer.imputation_value == "cat"

    def test_constant_stores_fill_value(self):
        imputer = PolarsImputer(strategy="constant", fill_value=99).fit(
            pl.Series([1.0, None])
        )
        assert imputer.imputation_value == 99

    def test_constant_stores_string_fill_value(self):
        imputer = PolarsImputer(strategy="constant", fill_value="missing").fit(
            pl.Series(["a", None])
        )
        assert imputer.imputation_value == "missing"

    # Edge cases: all-null series
    def test_mean_all_null_gives_none_imputation_value(self):
        s = pl.Series([None, None], dtype=pl.Float64)
        imputer = PolarsImputer(strategy="mean").fit(s)
        assert imputer.imputation_value is None

    def test_median_all_null_gives_none_imputation_value(self):
        s = pl.Series([None, None], dtype=pl.Float64)
        imputer = PolarsImputer(strategy="median").fit(s)
        assert imputer.imputation_value is None

    def test_most_frequent_all_null_gives_none_imputation_value(self):
        s = pl.Series([None, None], dtype=pl.Utf8)
        imputer = PolarsImputer(strategy="most_frequent").fit(s)
        assert imputer.imputation_value is None


# ---------------------------------------------------------------------------
# transform — type and state guards
# ---------------------------------------------------------------------------


class TestTransformGuards:
    def test_non_series_raises_type_error(self):
        imputer = PolarsImputer(strategy="mean").fit(pl.Series([1.0, 2.0]))
        with pytest.raises(TypeError, match="Polars Series"):
            imputer.transform([1.0, None])

    def test_before_fit_raises_runtime_error(self):
        with pytest.raises(RuntimeError, match="not been fitted"):
            PolarsImputer(strategy="mean").transform(pl.Series([1.0, None]))


# ---------------------------------------------------------------------------
# transform — correct output
# ---------------------------------------------------------------------------


class TestTransformOutput:
    def test_mean_fills_nulls_with_fitted_mean(self):
        imputer = PolarsImputer(strategy="mean").fit(pl.Series([1.0, 3.0, None]))
        # mean = 2.0
        result = imputer.transform(pl.Series([None, None, 5.0]))
        assert result.to_list() == [2.0, 2.0, 5.0]

    def test_median_fills_nulls(self):
        imputer = PolarsImputer(strategy="median").fit(pl.Series([1.0, 2.0, 3.0]))
        # median = 2.0
        result = imputer.transform(pl.Series([None, 4.0, None]))
        assert result.to_list() == [2.0, 4.0, 2.0]

    def test_most_frequent_fills_string_nulls(self):
        imputer = PolarsImputer(strategy="most_frequent").fit(
            pl.Series(["cat", "dog", "cat", None])
        )
        result = imputer.transform(pl.Series([None, "dog", None]))
        assert result.to_list() == ["cat", "dog", "cat"]

    def test_constant_fills_with_specified_value(self):
        imputer = PolarsImputer(strategy="constant", fill_value=-1).fit(
            pl.Series([1.0])
        )
        result = imputer.transform(pl.Series([None, 2.0, None], dtype=pl.Float64))
        assert result.to_list() == [-1.0, 2.0, -1.0]

    def test_no_nulls_column_passes_through_unchanged(self):
        s = pl.Series([1.0, 2.0, 3.0])
        result = PolarsImputer(strategy="mean").fit(s).transform(s)
        assert result.to_list() == [1.0, 2.0, 3.0]

    def test_all_null_column_left_unchanged_when_no_imputation_value(self):
        # all-null column → imputation_value is None → series returned as-is
        s = pl.Series([None, None], dtype=pl.Float64)
        result = PolarsImputer(strategy="mean").fit(s).transform(s)
        assert result.null_count() == 2

    def test_transform_does_not_mutate_input(self):
        s = pl.Series([1.0, None, 3.0])
        PolarsImputer(strategy="mean").fit(s).transform(s)
        assert s.null_count() == 1  # original unchanged


# ---------------------------------------------------------------------------
# fit_transform
# ---------------------------------------------------------------------------


class TestFitTransform:
    def test_equivalent_to_fit_then_transform(self):
        s = pl.Series([1.0, None, 3.0, None])
        by_steps = PolarsImputer(strategy="mean").fit(s).transform(s)
        by_combined = PolarsImputer(strategy="mean").fit_transform(s)
        assert by_steps.to_list() == by_combined.to_list()

    def test_fit_transform_with_most_frequent(self):
        s = pl.Series(["a", "a", "b", None])
        result = PolarsImputer(strategy="most_frequent").fit_transform(s)
        assert result.to_list() == ["a", "a", "b", "a"]

    def test_fit_transform_constant(self):
        s = pl.Series([None, 1.0, None])
        result = PolarsImputer(strategy="constant", fill_value=0.0).fit_transform(s)
        assert result.to_list() == [0.0, 1.0, 0.0]
