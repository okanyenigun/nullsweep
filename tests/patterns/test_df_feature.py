"""Tests for DatasetPatternManager and FeaturePatternManager."""

import warnings
from unittest.mock import MagicMock, patch

import numpy as np
import pandas as pd
import polars as pl
import pytest

from nullsweep.patterns.df import DatasetPatternManager
from nullsweep.patterns.feature import FeaturePatternManager


# ===========================================================================
# Shared fixtures
# ===========================================================================


@pytest.fixture
def df_monotone_pd():
    """'a' missing ⊆ 'b' missing → monotone."""
    return pd.DataFrame(
        {
            "x": [1.0, 2.0, 3.0, 4.0, 5.0],
            "a": [None, None, 3.0, 4.0, 5.0],
            "b": [None, None, None, 4.0, 5.0],
        }
    )


@pytest.fixture
def df_monotone_pl(df_monotone_pd):
    return pl.from_pandas(df_monotone_pd)


@pytest.fixture
def df_univariate_pd():
    """Only column 'b' has missing → univariate."""
    return pd.DataFrame(
        {
            "a": [1.0, 2.0, 3.0, 4.0],
            "b": [1.0, None, 3.0, None],
        }
    )


@pytest.fixture
def df_univariate_pl(df_univariate_pd):
    return pl.from_pandas(df_univariate_pd)


@pytest.fixture
def df_no_missing_pd():
    return pd.DataFrame({"a": [1.0, 2.0, 3.0], "b": [4.0, 5.0, 6.0]})


@pytest.fixture
def df_no_missing_pl(df_no_missing_pd):
    return pl.from_pandas(df_no_missing_pd)


@pytest.fixture
def df_mar_pd():
    """DataFrame usable by FeaturePatternManager — feature 'target' has missing."""
    return pd.DataFrame(
        {
            "target": [1.0, None, 3.0, None, 5.0, 6.0, None, 8.0, 9.0, None],
            "x": [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0, 8.0, 9.0, 10.0],
        }
    )


@pytest.fixture
def df_mar_pl(df_mar_pd):
    return pl.from_pandas(df_mar_pd)


# ===========================================================================
# DatasetPatternManager — constructor
# ===========================================================================


class TestDatasetPatternManagerInit:
    def test_instantiates_with_no_args(self):
        mgr = DatasetPatternManager()
        assert mgr.registry is not None

    def test_registry_contains_pandas_and_polars(self):
        mgr = DatasetPatternManager()
        assert "pandas" in mgr.registry
        assert "polars" in mgr.registry


# ===========================================================================
# DatasetPatternManager.detect_pattern — validation
# ===========================================================================


class TestDatasetPatternManagerValidation:
    def test_none_df_raises_type_error(self):
        with pytest.raises(TypeError, match="'df' must not be None"):
            DatasetPatternManager().detect_pattern(None)

    def test_dict_raises_type_error(self):
        with pytest.raises(TypeError):
            DatasetPatternManager().detect_pattern({"a": [1, 2]})

    def test_list_raises_type_error(self):
        with pytest.raises(TypeError):
            DatasetPatternManager().detect_pattern([[1, 2], [3, 4]])

    def test_string_raises_type_error(self):
        with pytest.raises(TypeError):
            DatasetPatternManager().detect_pattern("not_a_dataframe")

    def test_integer_raises_type_error(self):
        with pytest.raises(TypeError):
            DatasetPatternManager().detect_pattern(42)


# ===========================================================================
# DatasetPatternManager.detect_pattern — happy path (pandas)
# ===========================================================================


class TestDatasetPatternManagerPandas:
    def test_returns_two_tuple(self, df_univariate_pd):
        result = DatasetPatternManager().detect_pattern(df_univariate_pd)
        assert isinstance(result, tuple)
        assert len(result) == 2

    def test_label_is_string(self, df_univariate_pd):
        label, _ = DatasetPatternManager().detect_pattern(df_univariate_pd)
        assert isinstance(label, str)

    def test_details_is_dict(self, df_univariate_pd):
        _, details = DatasetPatternManager().detect_pattern(df_univariate_pd)
        assert isinstance(details, dict)

    def test_univariate_pattern_identified(self, df_univariate_pd):
        label, _ = DatasetPatternManager().detect_pattern(df_univariate_pd)
        assert label == "univariate"

    def test_monotone_pattern_identified(self, df_monotone_pd):
        label, _ = DatasetPatternManager().detect_pattern(df_monotone_pd)
        assert label == "monotone"

    def test_non_monotone_pattern_identified(self):
        df = pd.DataFrame(
            {
                "a": [None, 2.0, 3.0, 4.0],
                "b": [1.0, None, 3.0, 4.0],
            }
        )
        label, _ = DatasetPatternManager().detect_pattern(df)
        assert label == "non-monotone"

    def test_no_missing_returns_non_monotone(self, df_no_missing_pd):
        label, _ = DatasetPatternManager().detect_pattern(df_no_missing_pd)
        assert label == "non-monotone"

    def test_empty_df_does_not_raise(self):
        df = pd.DataFrame({"a": [], "b": []})
        result = DatasetPatternManager().detect_pattern(df)
        assert result[0] in ("univariate", "monotone", "non-monotone")

    def test_single_column_df_returns_valid_label(self):
        df = pd.DataFrame({"a": [1.0, None, 3.0]})
        label, _ = DatasetPatternManager().detect_pattern(df)
        assert label in ("univariate", "monotone", "non-monotone")

    def test_univariate_details_contain_column(self, df_univariate_pd):
        _, details = DatasetPatternManager().detect_pattern(df_univariate_pd)
        assert "column" in details
        assert details["column"] == "b"

    def test_monotone_details_contain_matrix(self, df_monotone_pd):
        _, details = DatasetPatternManager().detect_pattern(df_monotone_pd)
        assert "matrix" in details


# ===========================================================================
# DatasetPatternManager.detect_pattern — happy path (polars)
# ===========================================================================


class TestDatasetPatternManagerPolars:
    def test_returns_two_tuple(self, df_univariate_pl):
        result = DatasetPatternManager().detect_pattern(df_univariate_pl)
        assert isinstance(result, tuple)
        assert len(result) == 2

    def test_univariate_pattern_identified(self, df_univariate_pl):
        label, _ = DatasetPatternManager().detect_pattern(df_univariate_pl)
        assert label == "univariate"

    def test_monotone_pattern_identified(self, df_monotone_pl):
        label, _ = DatasetPatternManager().detect_pattern(df_monotone_pl)
        assert label == "monotone"

    def test_no_missing_returns_non_monotone(self, df_no_missing_pl):
        label, _ = DatasetPatternManager().detect_pattern(df_no_missing_pl)
        assert label == "non-monotone"


# ===========================================================================
# DatasetPatternManager — engine parity
# ===========================================================================


class TestDatasetPatternManagerParity:
    def test_pandas_polars_labels_match(self):
        frames = [
            pd.DataFrame({"a": [1.0, None, 3.0, 4.0], "b": [1.0, 2.0, 3.0, 4.0]}),
            pd.DataFrame({"a": [None, None, 3.0, 4.0], "b": [None, None, None, 4.0]}),
            pd.DataFrame({"a": [None, 2.0, 3.0, 4.0], "b": [1.0, None, 3.0, 4.0]}),
        ]
        mgr = DatasetPatternManager()
        for df_pd in frames:
            df_pl = pl.from_pandas(df_pd)
            label_pd, _ = mgr.detect_pattern(df_pd)
            label_pl, _ = mgr.detect_pattern(df_pl)
            assert label_pd == label_pl


# ===========================================================================
# FeaturePatternManager — constructor
# ===========================================================================


class TestFeaturePatternManagerInit:
    def test_instantiates_with_no_args(self):
        mgr = FeaturePatternManager()
        assert mgr.registry is not None

    def test_registry_contains_pandas_and_polars(self):
        mgr = FeaturePatternManager()
        assert "pandas" in mgr.registry
        assert "polars" in mgr.registry


# ===========================================================================
# FeaturePatternManager.detect_pattern — df validation
# ===========================================================================


class TestFeaturePatternManagerDfValidation:
    def test_none_df_raises_type_error(self):
        with pytest.raises(TypeError, match="'df' must not be None"):
            FeaturePatternManager().detect_pattern(None, "target")

    def test_dict_raises_type_error(self):
        with pytest.raises(TypeError):
            FeaturePatternManager().detect_pattern({"a": [1, 2]}, "a")

    def test_list_raises_type_error(self):
        with pytest.raises(TypeError):
            FeaturePatternManager().detect_pattern([[1, 2]], "col")

    def test_string_raises_type_error(self):
        with pytest.raises(TypeError):
            FeaturePatternManager().detect_pattern("df", "col")

    def test_integer_raises_type_error(self):
        with pytest.raises(TypeError):
            FeaturePatternManager().detect_pattern(123, "col")


# ===========================================================================
# FeaturePatternManager.detect_pattern — feature validation
# ===========================================================================


class TestFeaturePatternManagerFeatureValidation:
    def test_none_feature_raises_type_error(self, df_mar_pd):
        with pytest.raises(TypeError, match="'feature' must not be None"):
            FeaturePatternManager().detect_pattern(df_mar_pd, None)

    def test_integer_feature_raises_type_error(self, df_mar_pd):
        with pytest.raises(TypeError, match="'feature' must be a string"):
            FeaturePatternManager().detect_pattern(df_mar_pd, 0)

    def test_list_feature_raises_type_error(self, df_mar_pd):
        with pytest.raises(TypeError, match="'feature' must be a string"):
            FeaturePatternManager().detect_pattern(df_mar_pd, ["target"])

    def test_empty_string_raises_value_error(self, df_mar_pd):
        with pytest.raises(ValueError, match="empty string"):
            FeaturePatternManager().detect_pattern(df_mar_pd, "")

    def test_whitespace_only_raises_value_error(self, df_mar_pd):
        with pytest.raises(ValueError, match="empty string"):
            FeaturePatternManager().detect_pattern(df_mar_pd, "   ")

    def test_feature_not_in_columns_raises_value_error(self, df_mar_pd):
        with pytest.raises(ValueError, match="not found in DataFrame columns"):
            FeaturePatternManager().detect_pattern(df_mar_pd, "nonexistent_col")

    def test_feature_not_in_polars_columns_raises_value_error(self, df_mar_pl):
        with pytest.raises(ValueError, match="not found in DataFrame columns"):
            FeaturePatternManager().detect_pattern(df_mar_pl, "nonexistent_col")


# ===========================================================================
# FeaturePatternManager.detect_pattern — happy path (mocked)
# ===========================================================================


class TestFeaturePatternManagerHappyPath:
    def _mock_service(self, flag, data=None):
        """Return a mock service class whose instance returns (flag, data)."""
        if data is None:
            data = {}
        instance = MagicMock()
        instance.detect_pattern.return_value = (flag, data)
        cls = MagicMock(return_value=instance)
        return cls

    def test_returns_mar_evidence_when_flag_true(self, df_mar_pd):
        mgr = FeaturePatternManager()
        mock_cls = self._mock_service(True, {"p_value": 0.01})
        mgr.registry["pandas"] = mock_cls
        label, data = mgr.detect_pattern(df_mar_pd, "target")
        assert label == "MAR_evidence"
        assert data == {"p_value": 0.01}

    def test_returns_undetermined_when_flag_false(self, df_mar_pd):
        mgr = FeaturePatternManager()
        mock_cls = self._mock_service(False, {"p_value": 0.8})
        mgr.registry["pandas"] = mock_cls
        label, data = mgr.detect_pattern(df_mar_pd, "target")
        assert label == "undetermined"

    def test_returns_two_tuple(self, df_mar_pd):
        mgr = FeaturePatternManager()
        mgr.registry["pandas"] = self._mock_service(False)
        result = mgr.detect_pattern(df_mar_pd, "target")
        assert isinstance(result, tuple) and len(result) == 2

    def test_label_is_string(self, df_mar_pd):
        mgr = FeaturePatternManager()
        mgr.registry["pandas"] = self._mock_service(True)
        label, _ = mgr.detect_pattern(df_mar_pd, "target")
        assert isinstance(label, str)

    def test_polars_df_dispatches_to_polars_engine(self, df_mar_pl):
        mgr = FeaturePatternManager()
        mock_cls = self._mock_service(False)
        mgr.registry["polars"] = mock_cls
        mgr.detect_pattern(df_mar_pl, "target")
        mock_cls.assert_called_once()

    def test_pandas_df_dispatches_to_pandas_engine(self, df_mar_pd):
        mgr = FeaturePatternManager()
        mock_cls = self._mock_service(False)
        mgr.registry["pandas"] = mock_cls
        mgr.detect_pattern(df_mar_pd, "target")
        mock_cls.assert_called_once()

    def test_kwargs_forwarded_to_service(self, df_mar_pd):
        mgr = FeaturePatternManager()
        mock_cls = self._mock_service(False)
        mgr.registry["pandas"] = mock_cls
        mgr.detect_pattern(df_mar_pd, "target", threshold=0.05)
        _, call_kwargs = mock_cls.call_args
        assert "threshold" in call_kwargs

    def test_data_returned_unchanged(self, df_mar_pd):
        expected = {"coef": 1.23, "p_value": 0.001}
        mgr = FeaturePatternManager()
        mgr.registry["pandas"] = self._mock_service(True, expected)
        _, data = mgr.detect_pattern(df_mar_pd, "target")
        assert data == expected

    def test_all_missing_column_raises_no_error_on_detection(self, df_mar_pd):
        """Column with all missing values: validation should pass; service handles it."""
        df = df_mar_pd.copy()
        df["all_nan"] = np.nan
        mgr = FeaturePatternManager()
        mock_cls = self._mock_service(False)
        mgr.registry["pandas"] = mock_cls
        mgr.detect_pattern(df, "all_nan")
        mock_cls.assert_called_once()

    def test_no_missing_feature_passes_validation(self, df_mar_pd):
        """A feature with no missing values is still valid to check."""
        mgr = FeaturePatternManager()
        mock_cls = self._mock_service(False)
        mgr.registry["pandas"] = mock_cls
        mgr.detect_pattern(df_mar_pd, "x")
        mock_cls.assert_called_once()

    def test_output_label_limited_to_known_values(self, df_mar_pd):
        for flag in (True, False):
            mgr = FeaturePatternManager()
            mgr.registry["pandas"] = self._mock_service(flag)
            label, _ = mgr.detect_pattern(df_mar_pd, "target")
            assert label in ("MAR_evidence", "undetermined")
