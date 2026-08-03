"""Tests for visualization/funcs.py plot functions."""

import matplotlib

matplotlib.use("Agg")  # non-interactive backend, must be set before importing pyplot

from unittest.mock import MagicMock, patch

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import polars as pl
import pytest

from nullsweep.visualization.funcs import (
    _validate_df,
    plot_correlation,
    plot_dendrogram,
    plot_heatmap,
    plot_histogram,
    plot_matrix,
    plot_pair,
    plot_percentage,
    plot_upset_plot,
    plot_wordcloud,
)


# ===========================================================================
# Fixtures
# ===========================================================================


@pytest.fixture
def df_with_missing():
    return pd.DataFrame(
        {
            "a": [1.0, None, 3.0, None, 5.0],
            "b": [None, 2.0, 3.0, 4.0, 5.0],
            "c": [1.0, 2.0, None, 4.0, 5.0],
        }
    )


@pytest.fixture
def df_complete():
    return pd.DataFrame(
        {
            "a": [1.0, 2.0, 3.0, 4.0],
            "b": [5.0, 6.0, 7.0, 8.0],
        }
    )


@pytest.fixture(autouse=True)
def close_figures():
    """Close all matplotlib figures after each test to avoid resource leaks."""
    yield
    plt.close("all")


# ===========================================================================
# _validate_df helper
# ===========================================================================


class TestValidateDf:
    def test_none_raises_type_error(self):
        with pytest.raises(TypeError, match="must not be None"):
            _validate_df(None)

    def test_list_raises_type_error(self):
        with pytest.raises(TypeError, match="pandas DataFrame"):
            _validate_df([[1, 2], [3, 4]])

    def test_dict_raises_type_error(self):
        with pytest.raises(TypeError, match="pandas DataFrame"):
            _validate_df({"a": [1, 2]})

    def test_polars_df_raises_type_error(self):
        with pytest.raises(TypeError, match="pandas DataFrame"):
            _validate_df(pl.DataFrame({"a": [1, 2]}))

    def test_string_raises_type_error(self):
        with pytest.raises(TypeError, match="pandas DataFrame"):
            _validate_df("not_a_dataframe")

    def test_valid_dataframe_does_not_raise(self, df_with_missing):
        _validate_df(df_with_missing)  # no exception


# ===========================================================================
# Common df validation across all plot functions
# ===========================================================================

ALL_SIMPLE_PLOT_FUNCS = [
    plot_heatmap,
    plot_correlation,
    plot_percentage,
    plot_matrix,
    plot_dendrogram,
    plot_upset_plot,
    plot_pair,
    plot_histogram,
]


class TestPlotFunctionsCommonValidation:
    @pytest.mark.parametrize("func", ALL_SIMPLE_PLOT_FUNCS)
    def test_none_df_raises_type_error(self, func):
        with pytest.raises(TypeError, match="must not be None"):
            func(None)

    @pytest.mark.parametrize("func", ALL_SIMPLE_PLOT_FUNCS)
    def test_list_df_raises_type_error(self, func):
        with pytest.raises(TypeError, match="pandas DataFrame"):
            func([[1, 2], [3, 4]])

    @pytest.mark.parametrize("func", ALL_SIMPLE_PLOT_FUNCS)
    def test_dict_df_raises_type_error(self, func):
        with pytest.raises(TypeError, match="pandas DataFrame"):
            func({"a": [1, 2, 3]})

    def test_wordcloud_none_df_raises_type_error(self):
        with pytest.raises(TypeError, match="must not be None"):
            plot_wordcloud(None)

    def test_wordcloud_list_df_raises_type_error(self):
        with pytest.raises(TypeError, match="pandas DataFrame"):
            plot_wordcloud([[1, 2]])


# ===========================================================================
# Polars DataFrame auto-conversion (via @to_pandas)
# ===========================================================================


class TestPolarsConversion:
    def test_polars_df_accepted_by_percentage(self, df_with_missing):
        pl_df = pl.from_pandas(df_with_missing)
        fig = plot_percentage(pl_df)
        assert fig is not None

    def test_polars_df_accepted_by_histogram(self, df_with_missing):
        pl_df = pl.from_pandas(df_with_missing)
        fig = plot_histogram(pl_df, bins=5)
        assert fig is not None


# ===========================================================================
# plot_heatmap
# ===========================================================================


class TestPlotHeatmap:
    def test_returns_figure(self, df_with_missing):
        from matplotlib.figure import Figure

        fig = plot_heatmap(df_with_missing)
        assert isinstance(fig, Figure)


# ===========================================================================
# plot_percentage
# ===========================================================================


class TestPlotPercentage:
    def test_returns_figure(self, df_with_missing):
        from matplotlib.figure import Figure

        fig = plot_percentage(df_with_missing)
        assert isinstance(fig, Figure)

    def test_empty_df_raises_value_error(self):
        df = pd.DataFrame({"a": [], "b": []})
        with pytest.raises(ValueError, match="at least one row"):
            plot_percentage(df)


# ===========================================================================
# plot_histogram — bins validation
# ===========================================================================


class TestPlotHistogramBinsValidation:
    def test_float_bins_raises_type_error(self, df_with_missing):
        with pytest.raises(TypeError, match="'bins' must be an integer"):
            plot_histogram(df_with_missing, bins=5.5)

    def test_string_bins_raises_type_error(self, df_with_missing):
        with pytest.raises(TypeError, match="'bins' must be an integer"):
            plot_histogram(df_with_missing, bins="auto")

    def test_bool_bins_raises_type_error(self, df_with_missing):
        with pytest.raises(TypeError, match="'bins' must be an integer"):
            plot_histogram(df_with_missing, bins=True)

    def test_zero_bins_raises_value_error(self, df_with_missing):
        with pytest.raises(ValueError, match="positive integer"):
            plot_histogram(df_with_missing, bins=0)

    def test_negative_bins_raises_value_error(self, df_with_missing):
        with pytest.raises(ValueError, match="positive integer"):
            plot_histogram(df_with_missing, bins=-1)

    def test_valid_bins_returns_figure(self, df_with_missing):
        from matplotlib.figure import Figure

        fig = plot_histogram(df_with_missing, bins=10)
        assert isinstance(fig, Figure)


# ===========================================================================
# plot_wordcloud — validation
# ===========================================================================


class TestPlotWordcloudValidation:
    def test_float_width_raises_type_error(self, df_with_missing):
        with pytest.raises(TypeError, match="'width' must be a positive integer"):
            plot_wordcloud(df_with_missing, width=800.0)

    def test_bool_width_raises_type_error(self, df_with_missing):
        with pytest.raises(TypeError, match="'width' must be a positive integer"):
            plot_wordcloud(df_with_missing, width=True)

    def test_zero_width_raises_value_error(self, df_with_missing):
        with pytest.raises(ValueError, match="'width' must be a positive integer"):
            plot_wordcloud(df_with_missing, width=0)

    def test_negative_width_raises_value_error(self, df_with_missing):
        with pytest.raises(ValueError, match="'width' must be a positive integer"):
            plot_wordcloud(df_with_missing, width=-100)

    def test_float_height_raises_type_error(self, df_with_missing):
        with pytest.raises(TypeError, match="'height' must be a positive integer"):
            plot_wordcloud(df_with_missing, height=400.0)

    def test_bool_height_raises_type_error(self, df_with_missing):
        with pytest.raises(TypeError, match="'height' must be a positive integer"):
            plot_wordcloud(df_with_missing, height=False)

    def test_zero_height_raises_value_error(self, df_with_missing):
        with pytest.raises(ValueError, match="'height' must be a positive integer"):
            plot_wordcloud(df_with_missing, height=0)

    def test_negative_height_raises_value_error(self, df_with_missing):
        with pytest.raises(ValueError, match="'height' must be a positive integer"):
            plot_wordcloud(df_with_missing, height=-50)

    def test_no_missing_values_raises_value_error(self, df_complete):
        with pytest.raises(ValueError, match="no missing values"):
            plot_wordcloud(df_complete)

    def test_valid_call_returns_figure(self, df_with_missing):
        from matplotlib.figure import Figure

        fig = plot_wordcloud(df_with_missing)
        assert isinstance(fig, Figure)
