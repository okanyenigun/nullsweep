"""Tests for public API functions in api.py."""

import matplotlib

matplotlib.use("Agg")

from unittest.mock import MagicMock, patch

import pandas as pd
import polars as pl
import pytest

from nullsweep.api import (
    detect_feature_pattern,
    detect_global_pattern,
    impute_nulls,
    plot_missing_values,
)


# ===========================================================================
# Fixtures
# ===========================================================================


@pytest.fixture
def df_univariate():
    """Only column 'b' has missing → univariate pattern."""
    return pd.DataFrame(
        {
            "a": [1.0, 2.0, 3.0, 4.0, 5.0],
            "b": [1.0, None, 3.0, None, 5.0],
        }
    )


@pytest.fixture
def df_for_impute():
    return pd.DataFrame({"a": [1.0, None, 3.0, 4.0], "b": [None, 2.0, 3.0, 4.0]})


@pytest.fixture
def df_feature():
    """10-row DataFrame suitable for feature-pattern validation tests."""
    return pd.DataFrame(
        {
            "target": [1.0, None, 3.0, None, 5.0, 6.0, None, 8.0, 9.0, None],
            "x": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0],
        }
    )


# ===========================================================================
# detect_global_pattern — validation
# ===========================================================================


class TestDetectGlobalPatternValidation:
    def test_none_df_raises_type_error(self):
        with pytest.raises(TypeError, match="must not be None"):
            detect_global_pattern(None)

    def test_list_raises_type_error(self):
        with pytest.raises(TypeError):
            detect_global_pattern([[1, 2], [3, 4]])

    def test_dict_raises_type_error(self):
        with pytest.raises(TypeError):
            detect_global_pattern({"a": [1, 2]})

    def test_string_raises_type_error(self):
        with pytest.raises(TypeError):
            detect_global_pattern("not_a_dataframe")


# ===========================================================================
# detect_global_pattern — happy path
# ===========================================================================


class TestDetectGlobalPatternHappyPath:
    def test_returns_two_tuple(self, df_univariate):
        result = detect_global_pattern(df_univariate)
        assert isinstance(result, tuple) and len(result) == 2

    def test_label_is_string(self, df_univariate):
        label, _ = detect_global_pattern(df_univariate)
        assert isinstance(label, str)

    def test_details_is_dict(self, df_univariate):
        _, details = detect_global_pattern(df_univariate)
        assert isinstance(details, dict)

    def test_label_in_known_set(self, df_univariate):
        label, _ = detect_global_pattern(df_univariate)
        assert label in {"univariate", "monotone", "non-monotone"}

    def test_univariate_pattern_identified(self, df_univariate):
        label, _ = detect_global_pattern(df_univariate)
        assert label == "univariate"

    def test_polars_dataframe_accepted(self, df_univariate):
        label, _ = detect_global_pattern(pl.from_pandas(df_univariate))
        assert label == "univariate"


# ===========================================================================
# detect_feature_pattern — df validation
# ===========================================================================


class TestDetectFeaturePatternDfValidation:
    def test_none_df_raises_type_error(self):
        with pytest.raises(TypeError, match="'df' must not be None"):
            detect_feature_pattern(None, "target")

    def test_list_df_raises_type_error(self):
        with pytest.raises(TypeError):
            detect_feature_pattern([[1, 2]], "target")

    def test_string_df_raises_type_error(self):
        with pytest.raises(TypeError):
            detect_feature_pattern("not_a_df", "target")


# ===========================================================================
# detect_feature_pattern — feature_name validation
# ===========================================================================


class TestDetectFeaturePatternFeatureNameValidation:
    def test_none_feature_name_raises_type_error(self, df_feature):
        with pytest.raises(TypeError, match="'feature_name' must not be None"):
            detect_feature_pattern(df_feature, None)

    def test_integer_feature_name_raises_type_error(self, df_feature):
        with pytest.raises(TypeError, match="'feature_name' must be a string"):
            detect_feature_pattern(df_feature, 0)

    def test_list_feature_name_raises_type_error(self, df_feature):
        with pytest.raises(TypeError, match="'feature_name' must be a string"):
            detect_feature_pattern(df_feature, ["target"])

    def test_empty_feature_name_raises_value_error(self, df_feature):
        with pytest.raises(ValueError, match="empty string"):
            detect_feature_pattern(df_feature, "")

    def test_whitespace_feature_name_raises_value_error(self, df_feature):
        with pytest.raises(ValueError, match="empty string"):
            detect_feature_pattern(df_feature, "   ")


# ===========================================================================
# detect_feature_pattern — threshold validation
# ===========================================================================


class TestDetectFeaturePatternThresholds:
    def test_p_value_threshold_zero_raises_value_error(self, df_feature):
        with pytest.raises(ValueError, match="'p_value_threshold'"):
            detect_feature_pattern(df_feature, "target", p_value_threshold=0.0)

    def test_p_value_threshold_one_raises_value_error(self, df_feature):
        with pytest.raises(ValueError, match="'p_value_threshold'"):
            detect_feature_pattern(df_feature, "target", p_value_threshold=1.0)

    def test_p_value_threshold_above_one_raises_value_error(self, df_feature):
        with pytest.raises(ValueError, match="'p_value_threshold'"):
            detect_feature_pattern(df_feature, "target", p_value_threshold=1.5)

    def test_p_value_threshold_negative_raises_value_error(self, df_feature):
        with pytest.raises(ValueError, match="'p_value_threshold'"):
            detect_feature_pattern(df_feature, "target", p_value_threshold=-0.1)

    def test_p_value_threshold_string_raises_type_error(self, df_feature):
        with pytest.raises(TypeError, match="'p_value_threshold'"):
            detect_feature_pattern(df_feature, "target", p_value_threshold="0.05")

    def test_p_value_threshold_bool_raises_type_error(self, df_feature):
        with pytest.raises(TypeError, match="'p_value_threshold'"):
            detect_feature_pattern(df_feature, "target", p_value_threshold=True)

    def test_pseudo_r2_threshold_negative_raises_value_error(self, df_feature):
        with pytest.raises(ValueError, match="'pseudo_r_squared_threshold'"):
            detect_feature_pattern(
                df_feature, "target", pseudo_r_squared_threshold=-0.1
            )

    def test_pseudo_r2_threshold_one_raises_value_error(self, df_feature):
        with pytest.raises(ValueError, match="'pseudo_r_squared_threshold'"):
            detect_feature_pattern(df_feature, "target", pseudo_r_squared_threshold=1.0)

    def test_pseudo_r2_threshold_bool_raises_type_error(self, df_feature):
        with pytest.raises(TypeError, match="'pseudo_r_squared_threshold'"):
            detect_feature_pattern(
                df_feature, "target", pseudo_r_squared_threshold=True
            )

    def test_pseudo_r2_threshold_zero_is_accepted(self, df_feature):
        """0 is the lower bound: disables the R² gate."""
        with patch("nullsweep.patterns.feature.FeaturePatternManager") as M:
            inst = MagicMock()
            inst.detect_pattern.return_value = ("undetermined", {})
            M.return_value = inst
            label, _ = detect_feature_pattern(
                df_feature,
                "target",
                pseudo_r_squared_threshold=0.0,
                run_mcar_test=False,
            )
        assert label == "undetermined"

    def test_alpha_zero_raises_value_error(self, df_feature):
        with pytest.raises(ValueError, match="'alpha'"):
            detect_feature_pattern(df_feature, "target", alpha=0.0)

    def test_alpha_one_raises_value_error(self, df_feature):
        with pytest.raises(ValueError, match="'alpha'"):
            detect_feature_pattern(df_feature, "target", alpha=1.0)

    def test_alpha_string_raises_type_error(self, df_feature):
        with pytest.raises(TypeError, match="'alpha'"):
            detect_feature_pattern(df_feature, "target", alpha="0.05")

    def test_alpha_bool_raises_type_error(self, df_feature):
        with pytest.raises(TypeError, match="'alpha'"):
            detect_feature_pattern(df_feature, "target", alpha=False)


# ===========================================================================
# detect_feature_pattern — happy path (mocked)
# ===========================================================================


class TestDetectFeaturePatternHappyPath:
    def _mock_feature_manager(self, label, data=None):
        inst = MagicMock()
        inst.detect_pattern.return_value = (label, data or {})
        cls = MagicMock(return_value=inst)
        return cls

    def test_returns_mar_evidence(self, df_feature):
        with patch(
            "nullsweep.patterns.feature.FeaturePatternManager",
            self._mock_feature_manager("MAR_evidence", {}),
        ):
            label, details = detect_feature_pattern(
                df_feature, "target", run_mcar_test=False
            )
        assert label == "MAR_evidence"
        assert "mar_predictors" in details

    def test_returns_undetermined_no_mcar(self, df_feature):
        with patch(
            "nullsweep.patterns.feature.FeaturePatternManager",
            self._mock_feature_manager("undetermined", {}),
        ):
            label, details = detect_feature_pattern(
                df_feature, "target", run_mcar_test=False
            )
        assert label == "undetermined"

    def test_returns_mcar_consistent(self, df_feature):
        with patch(
            "nullsweep.patterns.feature.FeaturePatternManager",
            self._mock_feature_manager("undetermined", {}),
        ):
            with patch(
                "nullsweep.patterns.mcar.little.little_mcar_test",
                return_value={"applicable": True, "reject_mcar": False},
            ):
                label, details = detect_feature_pattern(
                    df_feature, "target", run_mcar_test=True
                )
        assert label == "MCAR_consistent"
        assert "mcar_test" in details

    def test_label_in_known_set(self, df_feature):
        with patch(
            "nullsweep.patterns.feature.FeaturePatternManager",
            self._mock_feature_manager("undetermined", {}),
        ):
            label, _ = detect_feature_pattern(df_feature, "target", run_mcar_test=False)
        assert label in {"MAR_evidence", "MCAR_consistent", "undetermined"}

    def test_polars_df_accepted(self):
        pl_df = pl.DataFrame(
            {
                "target": [1.0, None, 3.0, None, 5.0],
                "x": [1.0, 2.0, 3.0, 4.0, 5.0],
            }
        )
        inst = MagicMock()
        inst.detect_pattern.return_value = ("undetermined", {})
        cls = MagicMock(return_value=inst)
        with patch("nullsweep.patterns.feature.FeaturePatternManager", cls):
            label, _ = detect_feature_pattern(pl_df, "target", run_mcar_test=False)
        assert isinstance(label, str)


# ===========================================================================
# impute_nulls — validation
# ===========================================================================


class TestImputeNullsValidation:
    def test_none_df_raises_type_error(self):
        with pytest.raises(TypeError, match="'df' must not be None"):
            impute_nulls(None, strategy="mean")

    def test_list_df_raises_type_error(self):
        with pytest.raises(TypeError):
            impute_nulls([[1, None], [3, 4]], strategy="mean")

    def test_integer_strategy_raises_type_error(self, df_for_impute):
        with pytest.raises(TypeError, match="'strategy' must be a string"):
            impute_nulls(df_for_impute, strategy=1)

    def test_none_strategy_raises_type_error(self, df_for_impute):
        with pytest.raises(TypeError, match="'strategy' must be a string"):
            impute_nulls(df_for_impute, strategy=None)

    def test_empty_strategy_raises_value_error(self, df_for_impute):
        with pytest.raises(ValueError, match="empty string"):
            impute_nulls(df_for_impute, strategy="")

    def test_whitespace_strategy_raises_value_error(self, df_for_impute):
        with pytest.raises(ValueError, match="empty string"):
            impute_nulls(df_for_impute, strategy="   ")

    def test_string_strategy_params_raises_type_error(self, df_for_impute):
        with pytest.raises(TypeError, match="'strategy_params' must be a dict"):
            impute_nulls(df_for_impute, strategy="mean", strategy_params="bad")

    def test_list_strategy_params_raises_type_error(self, df_for_impute):
        with pytest.raises(TypeError, match="'strategy_params' must be a dict"):
            impute_nulls(df_for_impute, strategy="mean", strategy_params=[1, 2])

    def test_none_strategy_params_accepted(self, df_for_impute):
        result = impute_nulls(df_for_impute, strategy="mean", strategy_params=None)
        assert isinstance(result, pd.DataFrame)


# ===========================================================================
# impute_nulls — happy path
# ===========================================================================


class TestImputeNullsHappyPath:
    def test_returns_dataframe(self, df_for_impute):
        result = impute_nulls(df_for_impute, strategy="mean")
        assert isinstance(result, pd.DataFrame)

    def test_returns_new_object(self, df_for_impute):
        result = impute_nulls(df_for_impute, strategy="mean")
        assert result is not df_for_impute

    def test_input_not_mutated(self, df_for_impute):
        original_null_count = df_for_impute.isnull().sum().sum()
        impute_nulls(df_for_impute, strategy="mean")
        assert df_for_impute.isnull().sum().sum() == original_null_count

    def test_no_missing_values_in_result(self, df_for_impute):
        result = impute_nulls(df_for_impute, strategy="mean")
        assert result.isnull().sum().sum() == 0

    def test_single_column_imputed(self, df_for_impute):
        result = impute_nulls(df_for_impute, column="a", strategy="mean")
        assert isinstance(result, pd.DataFrame)

    def test_constant_strategy_with_fill_value(self, df_for_impute):
        result = impute_nulls(df_for_impute, strategy="constant", fill_value=0.0)
        assert result.isnull().sum().sum() == 0

    def test_deprecated_feature_kwarg_warns(self, df_for_impute):
        with pytest.warns(DeprecationWarning, match="deprecated"):
            result = impute_nulls(df_for_impute, strategy="mean", feature="a")
        assert isinstance(result, pd.DataFrame)

    def test_polars_df_accepted(self, df_for_impute):
        result = impute_nulls(pl.from_pandas(df_for_impute), strategy="mean")
        assert result is not None


# ===========================================================================
# plot_missing_values — validation
# ===========================================================================


class TestPlotMissingValuesValidation:
    def test_none_df_raises_type_error(self):
        with pytest.raises(TypeError, match="must not be None"):
            plot_missing_values(None, plot_type="heatmap")

    def test_invalid_plot_type_raises_value_error(self, df_for_impute):
        with pytest.raises(ValueError, match="Invalid plot_type"):
            plot_missing_values(df_for_impute, plot_type="nonexistent")

    def test_list_df_raises_type_error(self):
        with pytest.raises(TypeError):
            plot_missing_values([[1, None]], plot_type="heatmap")


# ===========================================================================
# plot_missing_values — happy path
# ===========================================================================


class TestPlotMissingValuesHappyPath:
    def test_percentage_returns_figure(self, df_for_impute):
        from matplotlib.figure import Figure

        fig = plot_missing_values(df_for_impute, plot_type="percentage")
        assert isinstance(fig, Figure)

    def test_histogram_returns_figure(self, df_for_impute):
        from matplotlib.figure import Figure

        fig = plot_missing_values(df_for_impute, plot_type="histogram")
        assert isinstance(fig, Figure)
