"""Tests for little_mcar_test."""

import warnings
import numpy as np
import pandas as pd
import polars as pl
import pytest

from nullsweep.patterns.mcar.little import little_mcar_test

EXPECTED_KEYS = {
    "label",
    "statistic",
    "df",
    "p_value",
    "reject_mcar",
    "n_patterns",
    "n_variables",
    "alpha",
    "applicable",
    "message",
}
VALID_LABELS = {"MCAR_consistent", "NOT_MCAR", "undetermined"}


# ===========================================================================
# Fixtures
# ===========================================================================


@pytest.fixture
def df_mcar():
    """50-row DataFrame with random (MCAR-consistent) missingness in 3 columns."""
    rng = np.random.RandomState(42)
    data = rng.randn(50, 3)
    for j in range(3):
        idx = rng.choice(50, size=10, replace=False)
        data[idx, j] = np.nan
    return pd.DataFrame(data, columns=["a", "b", "c"])


@pytest.fixture
def df_no_missing():
    """DataFrame with no missing values in numeric columns."""
    return pd.DataFrame({"a": [1.0, 2.0, 3.0], "b": [4.0, 5.0, 6.0]})


@pytest.fixture
def df_one_numeric():
    """DataFrame with only a single numeric column (p < 2)."""
    return pd.DataFrame({"a": [1.0, None, 3.0, None], "cat": ["x", "y", "x", "y"]})


@pytest.fixture
def df_constant_columns():
    """DataFrame where every numeric column has zero variance → all filtered out."""
    return pd.DataFrame({"a": [1.0, 1.0, None, 1.0], "b": [2.0, 2.0, 2.0, None]})


@pytest.fixture
def df_polars(df_mcar):
    return pl.from_pandas(df_mcar)


# ===========================================================================
# Input validation — df
# ===========================================================================


class TestLittleMcarInputDf:
    def test_none_raises_type_error(self):
        with pytest.raises(TypeError, match="DataFrame"):
            little_mcar_test(None)

    def test_dict_raises_type_error(self):
        with pytest.raises(TypeError, match="DataFrame"):
            little_mcar_test({"a": [1, None, 3]})

    def test_list_raises_type_error(self):
        with pytest.raises(TypeError, match="DataFrame"):
            little_mcar_test([[1, 2], [None, 4]])

    def test_string_raises_type_error(self):
        with pytest.raises(TypeError, match="DataFrame"):
            little_mcar_test("data")


# ===========================================================================
# Input validation — alpha
# ===========================================================================


class TestLittleMcarInputAlpha:
    @pytest.mark.parametrize("bad", ["0.05", None, []])
    def test_non_numeric_alpha_raises_type_error(self, df_mcar, bad):
        with pytest.raises(TypeError, match="alpha"):
            little_mcar_test(df_mcar, alpha=bad)

    def test_bool_alpha_raises_type_error(self, df_mcar):
        with pytest.raises(TypeError, match="alpha"):
            little_mcar_test(df_mcar, alpha=True)

    @pytest.mark.parametrize("bad_val", [0.0, 1.0, -0.1, 1.5])
    def test_out_of_range_alpha_raises_value_error(self, df_mcar, bad_val):
        with pytest.raises(ValueError, match="alpha"):
            little_mcar_test(df_mcar, alpha=bad_val)

    def test_valid_alpha_accepted(self, df_mcar):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            result = little_mcar_test(df_mcar, alpha=0.01)
        assert result["alpha"] == 0.01


# ===========================================================================
# Input validation — max_iter
# ===========================================================================


class TestLittleMcarInputMaxIter:
    def test_float_max_iter_raises_type_error(self, df_mcar):
        with pytest.raises(TypeError, match="max_iter"):
            little_mcar_test(df_mcar, max_iter=100.0)

    def test_bool_max_iter_raises_type_error(self, df_mcar):
        with pytest.raises(TypeError, match="max_iter"):
            little_mcar_test(df_mcar, max_iter=True)

    def test_string_max_iter_raises_type_error(self, df_mcar):
        with pytest.raises(TypeError, match="max_iter"):
            little_mcar_test(df_mcar, max_iter="100")

    @pytest.mark.parametrize("bad_val", [0, -1, -100])
    def test_non_positive_max_iter_raises_value_error(self, df_mcar, bad_val):
        with pytest.raises(ValueError, match="max_iter"):
            little_mcar_test(df_mcar, max_iter=bad_val)


# ===========================================================================
# Input validation — tol
# ===========================================================================


class TestLittleMcarInputTol:
    def test_bool_tol_raises_type_error(self, df_mcar):
        with pytest.raises(TypeError, match="tol"):
            little_mcar_test(df_mcar, tol=True)

    def test_string_tol_raises_type_error(self, df_mcar):
        with pytest.raises(TypeError, match="tol"):
            little_mcar_test(df_mcar, tol="1e-6")

    @pytest.mark.parametrize("bad_val", [0.0, -1e-6])
    def test_non_positive_tol_raises_value_error(self, df_mcar, bad_val):
        with pytest.raises(ValueError, match="tol"):
            little_mcar_test(df_mcar, tol=bad_val)


# ===========================================================================
# Input validation — ridge
# ===========================================================================


class TestLittleMcarInputRidge:
    def test_bool_ridge_raises_type_error(self, df_mcar):
        with pytest.raises(TypeError, match="ridge"):
            little_mcar_test(df_mcar, ridge=False)

    def test_string_ridge_raises_type_error(self, df_mcar):
        with pytest.raises(TypeError, match="ridge"):
            little_mcar_test(df_mcar, ridge="1e-6")

    def test_negative_ridge_raises_value_error(self, df_mcar):
        with pytest.raises(ValueError, match="ridge"):
            little_mcar_test(df_mcar, ridge=-1e-6)

    def test_zero_ridge_accepted(self, df_mcar):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            result = little_mcar_test(df_mcar, ridge=0.0)
        assert isinstance(result, dict)


# ===========================================================================
# Return structure
# ===========================================================================


class TestLittleMcarReturnStructure:
    def test_returns_dict_with_all_expected_keys(self, df_mcar):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            result = little_mcar_test(df_mcar)
        assert EXPECTED_KEYS == set(result.keys())

    def test_label_is_valid_value(self, df_mcar):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            result = little_mcar_test(df_mcar)
        assert result["label"] in VALID_LABELS

    def test_alpha_echoed_in_result(self, df_mcar):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            result = little_mcar_test(df_mcar, alpha=0.1)
        assert result["alpha"] == 0.1

    def test_applicable_true_when_test_runs(self, df_mcar):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            result = little_mcar_test(df_mcar)
        assert result["applicable"] is True

    def test_reject_mcar_is_bool_when_applicable(self, df_mcar):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            result = little_mcar_test(df_mcar)
        assert isinstance(result["reject_mcar"], bool)

    def test_statistic_is_non_negative_when_applicable(self, df_mcar):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            result = little_mcar_test(df_mcar)
        assert result["statistic"] >= 0.0

    def test_p_value_in_unit_interval_when_applicable(self, df_mcar):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            result = little_mcar_test(df_mcar)
        assert 0.0 <= result["p_value"] <= 1.0

    def test_n_variables_matches_numeric_column_count(self, df_mcar):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            result = little_mcar_test(df_mcar)
        assert result["n_variables"] == 3


# ===========================================================================
# Not-applicable early-exit paths
# ===========================================================================


class TestLittleMcarNotApplicable:
    def test_no_missing_values_returns_not_applicable(self, df_no_missing):
        result = little_mcar_test(df_no_missing)
        assert result["applicable"] is False
        assert result["label"] == "undetermined"
        assert "No missing values" in result["message"]

    def test_single_numeric_column_returns_not_applicable(self, df_one_numeric):
        result = little_mcar_test(df_one_numeric)
        assert result["applicable"] is False
        assert "two numeric columns" in result["message"]

    def test_constant_numeric_columns_returns_not_applicable(self, df_constant_columns):
        # All numeric columns have zero variance → filtered out → p < 2
        result = little_mcar_test(df_constant_columns)
        assert result["applicable"] is False

    def test_too_few_rows_returns_not_applicable(self):
        # Only 3 rows for 3 variables → n < p + 1
        df = pd.DataFrame(
            {
                "a": [1.0, None, 3.0],
                "b": [None, 2.0, 3.0],
                "c": [1.0, 2.0, None],
            }
        )
        result = little_mcar_test(df)
        assert result["applicable"] is False

    def test_not_applicable_has_none_statistic(self, df_no_missing):
        result = little_mcar_test(df_no_missing)
        assert result["statistic"] is None
        assert result["p_value"] is None
        assert result["reject_mcar"] is None


# ===========================================================================
# Polars DataFrame support
# ===========================================================================


class TestLittleMcarPolarsInput:
    def test_polars_df_accepted(self, df_polars):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            result = little_mcar_test(df_polars)
        assert isinstance(result, dict)
        assert EXPECTED_KEYS == set(result.keys())

    def test_polars_result_matches_pandas_result(self, df_mcar, df_polars):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            pandas_result = little_mcar_test(df_mcar)
            polars_result = little_mcar_test(df_polars)
        assert pandas_result["label"] == polars_result["label"]
        assert pandas_result["applicable"] == polars_result["applicable"]
