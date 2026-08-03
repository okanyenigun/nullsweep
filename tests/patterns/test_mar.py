"""Tests for MarTypeLogisticDetector (base), MarLRPandas, and MarLRPolars."""

import warnings
import numpy as np
import pandas as pd
import polars as pl
import pytest

from nullsweep.patterns.mar.pandas_lr import MarLRPandas
from nullsweep.patterns.mar.polars_lr import MarLRPolars


# ===========================================================================
# Fixtures
# ===========================================================================


@pytest.fixture
def df_basic():
    """Valid DataFrame with one numeric predictor and some missing values."""
    return pd.DataFrame(
        {
            "target": [1.0, None, 3.0, None, 5.0, 6.0, None, 8.0, 9.0, None],
            "x": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0],
        }
    )


@pytest.fixture
def df_mar_strong():
    """
    Large DataFrame where x strongly predicts missingness in target
    (prob(missing) = sigmoid(2.5*x)). Sufficient to reliably exceed the
    pseudo-R² threshold and produce a significant LRT p-value.
    """
    rng = np.random.RandomState(7)
    n = 400
    x = rng.randn(n)
    target = rng.randn(n)
    prob = 1.0 / (1.0 + np.exp(-2.5 * x))
    missing = rng.binomial(1, prob).astype(bool)
    target[missing] = np.nan
    return pd.DataFrame({"target": target, "x": x})


@pytest.fixture
def df_only_target():
    """DataFrame with only the target column — no candidate predictors."""
    return pd.DataFrame({"target": [1.0, None, 3.0, None]})


@pytest.fixture
def df_no_missing():
    """DataFrame where the target has no missing values."""
    return pd.DataFrame({"target": [1.0, 2.0, 3.0], "x": [4.0, 5.0, 6.0]})


@pytest.fixture
def df_with_cat():
    """DataFrame with a categorical predictor alongside the target."""
    return pd.DataFrame(
        {
            "target": [1.0, None, 3.0, None, 5.0, 6.0, None, 8.0],
            "group": ["A", "B", "A", "B", "A", "B", "A", "B"],
        }
    )


@pytest.fixture
def df_polars(df_basic):
    return pl.from_pandas(df_basic)


# ===========================================================================
# MarTypeLogisticDetector.__init__ (tested via MarLRPandas since base is ABC)
# ===========================================================================


class TestMarTypeLogisticDetectorInit:
    # --- df ---

    def test_none_df_raises_type_error(self):
        # MarLRPandas.__init__ validates df first → TypeError
        with pytest.raises(TypeError, match="pandas DataFrame"):
            MarLRPandas(None, "target")

    # --- feature ---

    def test_non_string_feature_raises_type_error(self, df_basic):
        with pytest.raises(TypeError, match="non-empty string"):
            MarLRPandas(df_basic, 42)

    def test_empty_string_feature_raises_type_error(self, df_basic):
        with pytest.raises(TypeError, match="non-empty string"):
            MarLRPandas(df_basic, "")

    def test_none_feature_raises_type_error(self, df_basic):
        with pytest.raises(TypeError, match="non-empty string"):
            MarLRPandas(df_basic, None)

    # --- p_value_threshold ---

    @pytest.mark.parametrize("bad", ["string", None, []])
    def test_non_numeric_p_value_threshold_raises_type_error(self, df_basic, bad):
        with pytest.raises(TypeError, match="p_value_threshold"):
            MarLRPandas(df_basic, "target", p_value_threshold=bad)

    def test_bool_p_value_threshold_raises_type_error(self, df_basic):
        with pytest.raises(TypeError, match="p_value_threshold"):
            MarLRPandas(df_basic, "target", p_value_threshold=True)

    @pytest.mark.parametrize("bad_val", [0.0, 1.0, -0.1, 1.5])
    def test_out_of_range_p_value_threshold_raises_value_error(self, df_basic, bad_val):
        with pytest.raises(ValueError, match="p_value_threshold"):
            MarLRPandas(df_basic, "target", p_value_threshold=bad_val)

    # --- pseudo_r_squared_threshold ---

    @pytest.mark.parametrize("bad", ["string", None, []])
    def test_non_numeric_pseudo_r_squared_threshold_raises_type_error(
        self, df_basic, bad
    ):
        with pytest.raises(TypeError, match="pseudo_r_squared_threshold"):
            MarLRPandas(df_basic, "target", pseudo_r_squared_threshold=bad)

    def test_bool_pseudo_r_squared_threshold_raises_type_error(self, df_basic):
        with pytest.raises(TypeError, match="pseudo_r_squared_threshold"):
            MarLRPandas(df_basic, "target", pseudo_r_squared_threshold=False)

    @pytest.mark.parametrize("bad_val", [0.0, 1.0, -0.5, 2.0])
    def test_out_of_range_pseudo_r_squared_threshold_raises_value_error(
        self, df_basic, bad_val
    ):
        with pytest.raises(ValueError, match="pseudo_r_squared_threshold"):
            MarLRPandas(df_basic, "target", pseudo_r_squared_threshold=bad_val)

    # --- include_categorical / multivariate ---

    def test_non_bool_include_categorical_raises_type_error(self, df_basic):
        with pytest.raises(TypeError, match="include_categorical"):
            MarLRPandas(df_basic, "target", include_categorical=1)

    def test_non_bool_multivariate_raises_type_error(self, df_basic):
        with pytest.raises(TypeError, match="multivariate"):
            MarLRPandas(df_basic, "target", multivariate="yes")

    # --- valid construction ---

    def test_valid_defaults_accepted(self, df_basic):
        det = MarLRPandas(df_basic, "target")
        assert det.feature == "target"
        assert det._mar is False
        assert det.p_value_threshold == 0.05
        assert det.pseudo_r_squared_threshold == 0.2

    def test_custom_valid_params_accepted(self, df_basic):
        det = MarLRPandas(
            df_basic,
            "target",
            p_value_threshold=0.01,
            pseudo_r_squared_threshold=0.1,
            include_categorical=False,
            multivariate=True,
        )
        assert det.p_value_threshold == 0.01
        assert det.include_categorical is False
        assert det.multivariate is True


# ===========================================================================
# MarTypeLogisticDetector._set_candidate_test_count
# ===========================================================================


class TestSetCandidateTestCount:
    @pytest.fixture
    def detector(self, df_basic):
        return MarLRPandas(df_basic, "target")

    def test_bool_count_raises_type_error(self, detector):
        with pytest.raises(TypeError, match="integer"):
            detector._set_candidate_test_count(True)

    def test_float_count_raises_type_error(self, detector):
        with pytest.raises(TypeError, match="integer"):
            detector._set_candidate_test_count(1.5)

    def test_string_count_raises_type_error(self, detector):
        with pytest.raises(TypeError, match="integer"):
            detector._set_candidate_test_count("5")

    def test_zero_clamps_to_one(self, detector):
        detector._set_candidate_test_count(0)
        assert detector._candidate_test_count == 1

    def test_negative_clamps_to_one(self, detector):
        detector._set_candidate_test_count(-10)
        assert detector._candidate_test_count == 1

    def test_positive_count_stored(self, detector):
        detector._set_candidate_test_count(7)
        assert detector._candidate_test_count == 7


# ===========================================================================
# MarLRPandas.__init__
# ===========================================================================


class TestMarLRPandasInit:
    def test_non_dataframe_raises_type_error(self):
        with pytest.raises(TypeError, match="pandas DataFrame"):
            MarLRPandas({"target": [1, None]}, "target")

    def test_polars_dataframe_raises_type_error(self):
        df = pl.DataFrame({"target": [1.0, None], "x": [1.0, 2.0]})
        with pytest.raises(TypeError, match="pandas DataFrame"):
            MarLRPandas(df, "target")

    def test_list_raises_type_error(self):
        with pytest.raises(TypeError, match="pandas DataFrame"):
            MarLRPandas([1, 2, 3], "target")

    def test_feature_not_in_columns_raises_value_error(self):
        df = pd.DataFrame({"a": [1.0, None]})
        with pytest.raises(ValueError, match="not found in the DataFrame"):
            MarLRPandas(df, "b")

    def test_valid_construction_stores_df(self, df_basic):
        det = MarLRPandas(df_basic, "target")
        assert det.df is df_basic

    def test_effective_p_threshold_applies_bonferroni(self, df_basic):
        det = MarLRPandas(df_basic, "target", p_value_threshold=0.05)
        det._set_candidate_test_count(5)
        assert det._effective_p_value_threshold() == pytest.approx(0.01)


# ===========================================================================
# MarLRPandas.detect_pattern
# ===========================================================================


class TestMarLRPandasDetectPattern:
    def test_returns_tuple_of_bool_and_dict(self, df_basic):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            is_mar, mappings = MarLRPandas(df_basic, "target").detect_pattern()
        assert isinstance(is_mar, bool)
        assert isinstance(mappings, dict)

    def test_result_dict_contains_only_candidate_columns(self, df_basic):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            _, mappings = MarLRPandas(df_basic, "target").detect_pattern()
        assert set(mappings.keys()) == {"x"}

    def test_mappings_values_are_bools(self, df_basic):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            _, mappings = MarLRPandas(df_basic, "target").detect_pattern()
        assert all(isinstance(v, bool) for v in mappings.values())

    def test_no_other_columns_returns_false_and_empty_dict(self, df_only_target):
        is_mar, mappings = MarLRPandas(df_only_target, "target").detect_pattern()
        assert is_mar is False
        assert mappings == {}

    def test_target_fully_observed_returns_false(self, df_no_missing):
        # Missingness indicator is all-zero → logistic regression has only one class
        is_mar, mappings = MarLRPandas(df_no_missing, "target").detect_pattern()
        assert is_mar is False

    def test_strong_mar_signal_detected(self, df_mar_strong):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            is_mar, mappings = MarLRPandas(df_mar_strong, "target").detect_pattern()
        assert is_mar is True
        assert mappings.get("x") is True

    def test_include_categorical_false_skips_string_columns(self, df_with_cat):
        # No numeric candidates, categorical disabled → no candidates → empty mappings
        is_mar, mappings = MarLRPandas(
            df_with_cat, "target", include_categorical=False
        ).detect_pattern()
        assert mappings == {}
        assert is_mar is False

    def test_include_categorical_true_screens_string_columns(self, df_with_cat):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            _, mappings = MarLRPandas(
                df_with_cat, "target", include_categorical=True
            ).detect_pattern()
        assert "group" in mappings

    def test_multivariate_mode_returns_same_structure(self, df_basic):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            is_mar, mappings = MarLRPandas(
                df_basic, "target", multivariate=True
            ).detect_pattern()
        assert isinstance(is_mar, bool)
        assert "x" in mappings

    def test_repeated_calls_do_not_accumulate_state(self, df_basic):
        det = MarLRPandas(df_basic, "target")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            r1 = det.detect_pattern()
            r2 = det.detect_pattern()
        assert r1 == r2


# ===========================================================================
# MarLRPolars.__init__
# ===========================================================================


class TestMarLRPolarsInit:
    def test_none_raises_type_error(self):
        with pytest.raises(TypeError, match="Polars DataFrame"):
            MarLRPolars(None, "target")

    def test_pandas_dataframe_raises_type_error(self, df_basic):
        with pytest.raises(TypeError, match="Polars DataFrame"):
            MarLRPolars(df_basic, "target")

    def test_dict_raises_type_error(self):
        with pytest.raises(TypeError, match="Polars DataFrame"):
            MarLRPolars({"target": [1.0, None]}, "target")

    def test_feature_not_in_columns_raises_value_error(self):
        df = pl.DataFrame({"a": [1.0, None]})
        with pytest.raises(ValueError, match="not found in the DataFrame"):
            MarLRPolars(df, "b")

    def test_invalid_p_value_threshold_propagates_to_base(self, df_polars):
        with pytest.raises(ValueError, match="p_value_threshold"):
            MarLRPolars(df_polars, "target", p_value_threshold=0.0)

    def test_valid_polars_df_converts_to_pandas(self, df_polars):
        det = MarLRPolars(df_polars, "target")
        # After __init__ the stored df is a pandas DataFrame (converted)
        assert isinstance(det.df, pd.DataFrame)
        assert det.feature == "target"

    def test_detect_pattern_works_end_to_end(self, df_polars):
        det = MarLRPolars(df_polars, "target")
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            is_mar, mappings = det.detect_pattern()
        assert isinstance(is_mar, bool)
        assert isinstance(mappings, dict)
