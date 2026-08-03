"""Shared pytest fixtures for the NullSweep test suite.

Fixtures here are intentionally small and general so individual test modules can
reuse them for both pandas and Polars paths.
"""
import numpy as np
import pandas as pd
import polars as pl
import pytest


@pytest.fixture
def missing_df() -> pd.DataFrame:
    """A small pandas DataFrame mixing numeric and categorical columns, each with
    missing values."""
    return pd.DataFrame(
        {
            "num_a": [1.0, np.nan, 3.0, 4.0, np.nan],
            "num_b": [10.0, 20.0, np.nan, 40.0, 50.0],
            "cat": ["x", "y", None, "x", "y"],
        }
    )


@pytest.fixture
def missing_pl_df(missing_df: pd.DataFrame) -> pl.DataFrame:
    """Polars twin of :func:`missing_df`."""
    return pl.from_pandas(missing_df)


@pytest.fixture
def complete_df() -> pd.DataFrame:
    """A small pandas DataFrame with no missing values."""
    return pd.DataFrame(
        {
            "num_a": [1.0, 2.0, 3.0, 4.0, 5.0],
            "num_b": [10.0, 20.0, 30.0, 40.0, 50.0],
            "cat": ["x", "y", "z", "x", "y"],
        }
    )
