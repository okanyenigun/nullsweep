"""Tests for ADataFramePatternDetector, PandasDFPatternDetector, PolarsDFPatternDetector."""

import numpy as np
import pandas as pd
import polars as pl
import pytest

from nullsweep.patterns.monotone.base import ADataFramePatternDetector
from nullsweep.patterns.monotone.pandas_engine import PandasDFPatternDetector
from nullsweep.patterns.monotone.polars_engine import PolarsDFPatternDetector


# ===========================================================================
# Shared DataFrames
# ===========================================================================


def _make_univariate_pd():
    """Only column 'b' has missing values → univariate pattern."""
    return pd.DataFrame(
        {
            "a": [1.0, 2.0, 3.0, 4.0],
            "b": [1.0, None, 3.0, None],
        }
    )


def _make_monotone_pd():
    """
    'a' missing at rows {0,1}, 'b' missing at rows {0,1,2}.
    {0,1} ⊆ {0,1,2} → monotone.
    """
    return pd.DataFrame(
        {
            "x": [1.0, 2.0, 3.0, 4.0, 5.0],
            "a": [None, None, 3.0, 4.0, 5.0],
            "b": [None, None, None, 4.0, 5.0],
        }
    )


def _make_non_monotone_pd():
    """
    'a' missing at {0}, 'b' missing at {1}: neither is a subset → non-monotone.
    """
    return pd.DataFrame(
        {
            "a": [None, 2.0, 3.0, 4.0],
            "b": [1.0, None, 3.0, 4.0],
        }
    )


def _make_no_missing_pd():
    return pd.DataFrame({"a": [1.0, 2.0, 3.0], "b": [4.0, 5.0, 6.0]})


def _make_single_col_missing_pd():
    """Single column with missing values → univariate."""
    return pd.DataFrame({"a": [1.0, None, 3.0, None]})


@pytest.fixture
def df_univariate_pd():
    return _make_univariate_pd()


@pytest.fixture
def df_monotone_pd():
    return _make_monotone_pd()


@pytest.fixture
def df_non_monotone_pd():
    return _make_non_monotone_pd()


@pytest.fixture
def df_no_missing_pd():
    return _make_no_missing_pd()


@pytest.fixture
def df_univariate_pl():
    return pl.from_pandas(_make_univariate_pd())


@pytest.fixture
def df_monotone_pl():
    return pl.from_pandas(_make_monotone_pd())


@pytest.fixture
def df_non_monotone_pl():
    return pl.from_pandas(_make_non_monotone_pd())


@pytest.fixture
def df_no_missing_pl():
    return pl.from_pandas(_make_no_missing_pd())


# ===========================================================================
# ADataFramePatternDetector.__init__ (via PandasDFPatternDetector)
# ===========================================================================


class TestADataFramePatternDetectorInit:
    def test_none_raises_type_error(self):
        # PandasDFPatternDetector catches non-DataFrame first; base catches None
        # if a subclass skips its own type check
        with pytest.raises(TypeError):
            PandasDFPatternDetector(None)

    def test_stores_df(self, df_univariate_pd):
        det = PandasDFPatternDetector(df_univariate_pd)
        assert det.df is df_univariate_pd


# ===========================================================================
# ADataFramePatternDetector._monotone_implications (static)
# ===========================================================================


class TestMonotoneImplications:
    def test_1d_array_raises_value_error(self):
        with pytest.raises(ValueError, match="2-dimensional"):
            ADataFramePatternDetector._monotone_implications(
                np.array([True, False, True])
            )

    def test_scalar_raises_value_error(self):
        with pytest.raises(ValueError, match="2-dimensional"):
            ADataFramePatternDetector._monotone_implications(np.array(True))

    def test_returns_implication_matrix_and_bool(self):
        mask = np.array([[True, True], [True, False], [False, False]])
        implication, monotone = ADataFramePatternDetector._monotone_implications(mask)
        assert implication.shape == (2, 2)
        assert isinstance(monotone, (bool, np.bool_))

    def test_diagonal_is_all_false(self):
        mask = np.array([[True, True], [False, True]])
        implication, _ = ADataFramePatternDetector._monotone_implications(mask)
        assert not implication[0, 0]
        assert not implication[1, 1]

    def test_single_column_returns_false_monotone(self):
        mask = np.array([[True], [False], [True]])
        _, monotone = ADataFramePatternDetector._monotone_implications(mask)
        assert monotone is False

    def test_known_monotone_chain_detected(self):
        # col0 missing at {0,1}, col1 missing at {0,1,2}: col0 implies col1
        mask = np.array(
            [
                [True, True],
                [True, True],
                [False, True],
                [False, False],
            ]
        )
        implication, monotone = ADataFramePatternDetector._monotone_implications(mask)
        assert implication[0, 1]  # col0 missing → col1 missing
        assert not implication[1, 0]  # reverse does not hold
        assert monotone is True

    def test_non_monotone_chain_not_detected(self):
        # col0 missing at {0}, col1 missing at {1}: cross-pattern
        mask = np.array(
            [
                [True, False],
                [False, True],
                [False, False],
            ]
        )
        _, monotone = ADataFramePatternDetector._monotone_implications(mask)
        assert monotone is False

    def test_all_missing_same_rows_is_monotone(self):
        # Both columns missing at the same rows: trivially monotone
        mask = np.array([[True, True], [False, False], [True, True]])
        _, monotone = ADataFramePatternDetector._monotone_implications(mask)
        assert monotone is True

    def test_zero_column_mask_returns_empty_matrix(self):
        mask = np.zeros((5, 0), dtype=bool)
        implication, monotone = ADataFramePatternDetector._monotone_implications(mask)
        assert implication.shape == (0, 0)
        assert monotone is False


# ===========================================================================
# PandasDFPatternDetector.__init__
# ===========================================================================


class TestPandasDFPatternDetectorInit:
    def test_none_raises_type_error(self):
        with pytest.raises(TypeError, match="pandas DataFrame"):
            PandasDFPatternDetector(None)

    def test_dict_raises_type_error(self):
        with pytest.raises(TypeError, match="pandas DataFrame"):
            PandasDFPatternDetector({"a": [1, 2]})

    def test_polars_dataframe_raises_type_error(self, df_univariate_pl):
        with pytest.raises(TypeError, match="pandas DataFrame"):
            PandasDFPatternDetector(df_univariate_pl)

    def test_list_raises_type_error(self):
        with pytest.raises(TypeError, match="pandas DataFrame"):
            PandasDFPatternDetector([[1, 2], [3, 4]])

    def test_valid_df_accepted(self, df_univariate_pd):
        det = PandasDFPatternDetector(df_univariate_pd)
        assert isinstance(det.df, pd.DataFrame)


# ===========================================================================
# PandasDFPatternDetector.detect_univariate
# ===========================================================================


class TestPandasDetectUnivariate:
    def test_returns_column_name_when_only_one_column_has_missing(
        self, df_univariate_pd
    ):
        result = PandasDFPatternDetector(df_univariate_pd).detect_univariate()
        assert result == "b"

    def test_returns_none_when_multiple_columns_have_missing(self, df_non_monotone_pd):
        result = PandasDFPatternDetector(df_non_monotone_pd).detect_univariate()
        assert result is None

    def test_returns_none_when_no_missing_values(self, df_no_missing_pd):
        result = PandasDFPatternDetector(df_no_missing_pd).detect_univariate()
        assert result is None

    def test_single_column_with_missing_is_univariate(self):
        df = pd.DataFrame({"a": [1.0, None, 3.0]})
        result = PandasDFPatternDetector(df).detect_univariate()
        assert result == "a"

    def test_single_column_no_missing_returns_none(self):
        df = pd.DataFrame({"a": [1.0, 2.0, 3.0]})
        result = PandasDFPatternDetector(df).detect_univariate()
        assert result is None


# ===========================================================================
# PandasDFPatternDetector.detect_monotone
# ===========================================================================


class TestPandasDetectMonotone:
    def test_no_missing_returns_false_and_empty_df(self, df_no_missing_pd):
        is_monotone, matrix = PandasDFPatternDetector(
            df_no_missing_pd
        ).detect_monotone()
        assert is_monotone is False
        assert isinstance(matrix, pd.DataFrame)
        assert matrix.empty

    def test_monotone_pattern_detected(self, df_monotone_pd):
        is_monotone, matrix = PandasDFPatternDetector(df_monotone_pd).detect_monotone()
        assert is_monotone is True
        assert isinstance(matrix, pd.DataFrame)

    def test_non_monotone_pattern_returns_false(self, df_non_monotone_pd):
        is_monotone, _ = PandasDFPatternDetector(df_non_monotone_pd).detect_monotone()
        assert is_monotone is False

    def test_matrix_index_and_columns_are_missing_columns(self, df_monotone_pd):
        _, matrix = PandasDFPatternDetector(df_monotone_pd).detect_monotone()
        # 'x' has no missing values, so it's excluded; 'a' and 'b' are included
        assert set(matrix.index) == {"a", "b"}
        assert set(matrix.columns) == {"a", "b"}

    def test_matrix_diagonal_is_false(self, df_monotone_pd):
        _, matrix = PandasDFPatternDetector(df_monotone_pd).detect_monotone()
        for col in matrix.columns:
            assert not matrix.loc[col, col]


# ===========================================================================
# PandasDFPatternDetector.detect_pattern
# ===========================================================================


class TestPandasDetectPattern:
    def test_univariate_pattern_identified(self, df_univariate_pd):
        label, details = PandasDFPatternDetector(df_univariate_pd).detect_pattern()
        assert label == "univariate"
        assert details["column"] == "b"

    def test_monotone_pattern_identified(self, df_monotone_pd):
        label, details = PandasDFPatternDetector(df_monotone_pd).detect_pattern()
        assert label == "monotone"
        assert "matrix" in details

    def test_non_monotone_pattern_identified(self, df_non_monotone_pd):
        label, details = PandasDFPatternDetector(df_non_monotone_pd).detect_pattern()
        assert label == "non-monotone"
        assert details == {}

    def test_no_missing_returns_non_monotone(self, df_no_missing_pd):
        label, _ = PandasDFPatternDetector(df_no_missing_pd).detect_pattern()
        assert label == "non-monotone"


# ===========================================================================
# PolarsDFPatternDetector.__init__
# ===========================================================================


class TestPolarsDFPatternDetectorInit:
    def test_none_raises_type_error(self):
        with pytest.raises(TypeError, match="Polars DataFrame"):
            PolarsDFPatternDetector(None)

    def test_pandas_dataframe_raises_type_error(self, df_univariate_pd):
        with pytest.raises(TypeError, match="Polars DataFrame"):
            PolarsDFPatternDetector(df_univariate_pd)

    def test_dict_raises_type_error(self):
        with pytest.raises(TypeError, match="Polars DataFrame"):
            PolarsDFPatternDetector({"a": [1, 2]})

    def test_valid_polars_df_accepted(self, df_univariate_pl):
        det = PolarsDFPatternDetector(df_univariate_pl)
        assert isinstance(det.df, pl.DataFrame)


# ===========================================================================
# PolarsDFPatternDetector.detect_univariate
# ===========================================================================


class TestPolarsDetectUnivariate:
    def test_returns_column_name_when_only_one_column_has_missing(
        self, df_univariate_pl
    ):
        result = PolarsDFPatternDetector(df_univariate_pl).detect_univariate()
        assert result == "b"

    def test_returns_none_when_multiple_columns_have_missing(self, df_non_monotone_pl):
        result = PolarsDFPatternDetector(df_non_monotone_pl).detect_univariate()
        assert result is None

    def test_returns_none_when_no_missing_values(self, df_no_missing_pl):
        result = PolarsDFPatternDetector(df_no_missing_pl).detect_univariate()
        assert result is None

    def test_single_column_with_missing_is_univariate(self):
        df = pl.DataFrame({"a": [1.0, None, 3.0]})
        result = PolarsDFPatternDetector(df).detect_univariate()
        assert result == "a"

    def test_single_column_no_missing_returns_none(self):
        df = pl.DataFrame({"a": [1.0, 2.0, 3.0]})
        result = PolarsDFPatternDetector(df).detect_univariate()
        assert result is None


# ===========================================================================
# PolarsDFPatternDetector.detect_monotone
# ===========================================================================


class TestPolarsDetectMonotone:
    def test_no_missing_returns_false_and_empty_df(self, df_no_missing_pl):
        is_monotone, matrix = PolarsDFPatternDetector(
            df_no_missing_pl
        ).detect_monotone()
        assert is_monotone is False
        assert isinstance(matrix, pl.DataFrame)
        assert matrix.is_empty()

    def test_monotone_pattern_detected(self, df_monotone_pl):
        is_monotone, matrix = PolarsDFPatternDetector(df_monotone_pl).detect_monotone()
        assert is_monotone is True
        assert isinstance(matrix, pl.DataFrame)

    def test_non_monotone_pattern_returns_false(self, df_non_monotone_pl):
        is_monotone, _ = PolarsDFPatternDetector(df_non_monotone_pl).detect_monotone()
        assert is_monotone is False

    def test_matrix_columns_are_missing_columns_only(self, df_monotone_pl):
        _, matrix = PolarsDFPatternDetector(df_monotone_pl).detect_monotone()
        # 'x' has no missing values → excluded; 'a' and 'b' are included
        assert set(matrix.columns) == {"a", "b"}

    def test_matrix_diagonal_is_false(self, df_monotone_pl):
        _, matrix = PolarsDFPatternDetector(df_monotone_pl).detect_monotone()
        for i, col in enumerate(matrix.columns):
            assert not matrix[col][i]


# ===========================================================================
# PolarsDFPatternDetector.detect_pattern
# ===========================================================================


class TestPolarsDetectPattern:
    def test_univariate_pattern_identified(self, df_univariate_pl):
        label, details = PolarsDFPatternDetector(df_univariate_pl).detect_pattern()
        assert label == "univariate"
        assert details["column"] == "b"

    def test_monotone_pattern_identified(self, df_monotone_pl):
        label, details = PolarsDFPatternDetector(df_monotone_pl).detect_pattern()
        assert label == "monotone"
        assert "matrix" in details

    def test_non_monotone_pattern_identified(self, df_non_monotone_pl):
        label, details = PolarsDFPatternDetector(df_non_monotone_pl).detect_pattern()
        assert label == "non-monotone"
        assert details == {}

    def test_no_missing_returns_non_monotone(self, df_no_missing_pl):
        label, _ = PolarsDFPatternDetector(df_no_missing_pl).detect_pattern()
        assert label == "non-monotone"


# ===========================================================================
# Pandas/Polars result parity
# ===========================================================================


class TestEngineParity:
    def test_detect_pattern_label_matches(self):
        for make in [_make_univariate_pd, _make_monotone_pd, _make_non_monotone_pd]:
            df_pd = make()
            df_pl = pl.from_pandas(df_pd)
            label_pd, _ = PandasDFPatternDetector(df_pd).detect_pattern()
            label_pl, _ = PolarsDFPatternDetector(df_pl).detect_pattern()
            assert label_pd == label_pl, (
                f"Mismatch for {make.__name__}: {label_pd!r} vs {label_pl!r}"
            )
