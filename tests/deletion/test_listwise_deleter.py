"""Tests for the row-deletion handlers ``ListWiseDeleterPandas`` and
``ListWiseDeleterPolars``.

Both drop rows whose count/proportion of missing values meets a threshold. The
pandas handler additionally supports restricting the check to specific columns;
the Polars handler always considers every column.
"""
import inspect

import pandas as pd
import polars as pl
import pytest

from nullsweep.deletion.pandas_engine.listwise import ListWiseDeleterPandas
from nullsweep.deletion.polars_engine.listwise import ListWiseDeleterPolars

# `id` is complete and identifies rows; a/b/c carry the missingness.
# Missing values per row over [id, a, b, c]: r0=0, r1=1, r2=2, r3=1.
ROWS = {
    "id": [0, 1, 2, 3],
    "a": [1.0, None, None, 4.0],
    "b": [1.0, 2.0, None, 4.0],
    "c": [1.0, 2.0, 3.0, None],
}

ENGINES = [
    pytest.param((ListWiseDeleterPandas, pd.DataFrame), id="pandas"),
    pytest.param((ListWiseDeleterPolars, pl.DataFrame), id="polars"),
]


@pytest.fixture(params=ENGINES)
def engine(request):
    Handler, make = request.param
    return Handler, make, make(ROWS)


def _ids(result):
    """Surviving row ids, engine-agnostic."""
    return result["id"].to_list()


# --- constructor validation (both engines) ----------------------------------

@pytest.mark.parametrize("Handler", [ListWiseDeleterPandas, ListWiseDeleterPolars])
class TestConstructorValidation:
    def test_non_numeric_threshold_raises_type_error(self, Handler):
        with pytest.raises(TypeError):
            Handler(threshold="half")

    @pytest.mark.parametrize("bad", [-0.1, 1.5])
    def test_float_threshold_out_of_range_raises(self, Handler, bad):
        with pytest.raises(ValueError):
            Handler(threshold=bad)

    def test_negative_int_threshold_raises(self, Handler):
        with pytest.raises(ValueError):
            Handler(threshold=-1)


# --- threshold-based row deletion (both engines) ----------------------------

def test_int_threshold_drops_rows_at_or_above_count(engine):
    Handler, _, df = engine
    result = Handler(threshold=2).fit_transform(df)  # drop rows with >= 2 missing
    assert _ids(result) == [0, 1, 3]


def test_strict_int_threshold_keeps_only_complete_rows(engine):
    Handler, _, df = engine
    result = Handler(threshold=1).fit_transform(df)  # keep rows with 0 missing
    assert _ids(result) == [0]


def test_float_threshold_drops_rows_at_or_above_ratio(engine):
    Handler, _, df = engine
    result = Handler(threshold=0.5).fit_transform(df)
    assert _ids(result) == [0, 1, 3]


def test_pandas_and_polars_agree(engine):
    # Same threshold, same data -> same surviving rows on both engines.
    Handler, _, df = engine
    assert _ids(Handler(threshold=2).fit_transform(df)) == [0, 1, 3]


def test_fit_returns_self(engine):
    Handler, _, df = engine
    deleter = Handler(threshold=2)
    assert deleter.fit(df) is deleter


def test_does_not_mutate_input(engine):
    Handler, _, df = engine
    before = len(df)
    Handler(threshold=1).fit_transform(df)
    assert len(df) == before


def test_transform_before_fit_raises(engine):
    Handler, _, df = engine
    with pytest.raises(ValueError, match="No condition to filter rows"):
        Handler(threshold=2).transform(df)


# --- pandas-only: column subset ---------------------------------------------

def test_pandas_column_subset_considers_only_that_column():
    df = pd.DataFrame(ROWS)
    # Only column 'a' is checked; 'a' is missing at rows 1 and 2, so they drop.
    result = ListWiseDeleterPandas(threshold=0.5, column="a").fit_transform(df)
    assert result["id"].to_list() == [0, 3]


def test_pandas_column_not_found_raises():
    df = pd.DataFrame(ROWS)
    with pytest.raises(ValueError, match="not found in DataFrame"):
        ListWiseDeleterPandas(column="ghost").fit(df)


def test_polars_listwise_has_no_column_parameter():
    # The Polars handler intentionally always considers every column.
    params = inspect.signature(ListWiseDeleterPolars.__init__).parameters
    assert "column" not in params
