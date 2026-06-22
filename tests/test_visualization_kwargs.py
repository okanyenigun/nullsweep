import pytest

matplotlib = pytest.importorskip("matplotlib")
matplotlib.use("Agg")
pytest.importorskip("seaborn")
pytest.importorskip("missingno")
pytest.importorskip("wordcloud")
pytest.importorskip("upsetplot")

import pandas as pd
from matplotlib.figure import Figure

from nullsweep.api import plot_missing_values
from nullsweep.visualization.funcs import PLOT_FUNCTIONS


def test_plot_missing_values_forwards_kwargs_to_registered_function():
    df = pd.DataFrame({"a": [1.0, None], "b": [None, 2.0]})

    fig = plot_missing_values(
        df,
        "heatmap",
        figsize=(4, 3),
        cmap="magma",
        cbar=True,
        title="Custom Missing Heatmap",
    )

    assert isinstance(fig, Figure)
    assert fig.get_size_inches().tolist() == pytest.approx([4, 3])
    assert fig.axes[0].get_title() == "Custom Missing Heatmap"


def test_plot_registry_supports_dendrogram_aliases():
    assert "dendogram" in PLOT_FUNCTIONS
    assert "dendrogram" in PLOT_FUNCTIONS
    assert PLOT_FUNCTIONS["dendogram"] is PLOT_FUNCTIONS["dendrogram"]


def test_percentage_plot_accepts_customization_kwargs():
    df = pd.DataFrame({"a": [1.0, None], "b": [None, None]})

    fig = plot_missing_values(
        df,
        "percentage",
        figsize=(5, 2),
        color="red",
        title="Custom Percentage",
    )

    assert isinstance(fig, Figure)
    assert fig.get_size_inches().tolist() == pytest.approx([5, 2])
    assert fig.axes[0].get_title() == "Custom Percentage"
