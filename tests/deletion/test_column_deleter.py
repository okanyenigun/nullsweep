"""Tests for the column-deletion handlers ``ColumnDeleterPandas`` and
``ColumnDeleterPolars``.

Both engines share an identical constructor and fit/transform contract, so most
tests run against both via parametrization.
"""
import pandas as pd
import polars as pl
import pytest

from nullsweep.deletion.pandas_engine.column import ColumnDeleterPandas
from nullsweep.deletion.polars_engine.column import ColumnDeleterPolars

# col_a: 2/5 missing (40%), col_b: 1/5 (20%), col_c: complete.
DATA = {
    "col_a": [1.0, None, None, 4.0, 5.0],
    "col_b": [1.0, 2.0, 3.0, None, 5.0],
    "col_c": [1.0, 2.0, 3.0, 4.0, 5.0],
}

ENGINES = [
    pytest.param((ColumnDeleterPandas, pd.DataFrame), id="pandas"),
    pytest.param((ColumnDeleterPolars, pl.DataFrame), id="polars"),
]


@pytest.fixture(params=ENGINES)
def engine(request):
    Handler, make = request.param
    return Handler, make, make(DATA)


# --- constructor validation -------------------------------------------------

@pytest.mark.parametrize("Handler", [ColumnDeleterPandas, ColumnDeleterPolars])
class TestConstructorValidation:
    def test_non_numeric_threshold_raises_type_error(self, Handler):
        with pytest.raises(TypeError):
            Handler(threshold="high")

    @pytest.mark.parametrize("bad", [-0.1, 1.5])
    def test_float_threshold_out_of_range_raises(self, Handler, bad):
        with pytest.raises(ValueError):
            Handler(threshold=bad)

    def test_negative_int_threshold_raises(self, Handler):
        with pytest.raises(ValueError):
            Handler(threshold=-1)

    @pytest.mark.parametrize("ok", [None, 0, 2, 0.0, 0.5, 1.0])
    def test_valid_threshold_accepted(self, Handler, ok):
        Handler(threshold=ok)  # must not raise


# --- explicit column(s) -----------------------------------------------------

def test_deletes_single_named_column(engine):
    Handler, _, df = engine
    result = Handler(column="col_a").fit_transform(df)
    assert set(result.columns) == {"col_b", "col_c"}


def test_deletes_list_of_columns(engine):
    Handler, _, df = engine
    result = Handler(column=["col_a", "col_b"]).fit_transform(df)
    assert list(result.columns) == ["col_c"]


def test_nonexistent_column_raises(engine):
    Handler, _, df = engine
    with pytest.raises(ValueError, match="None of the specified columns"):
        Handler(column="ghost").fit(df)


def test_mixed_existing_and_missing_columns_keeps_existing(engine):
    Handler, _, df = engine
    result = Handler(column=["col_a", "ghost"]).fit_transform(df)
    assert set(result.columns) == {"col_b", "col_c"}


# --- threshold-based (column=None) ------------------------------------------

def test_threshold_none_drops_any_column_with_missing(engine):
    Handler, _, df = engine
    result = Handler(threshold=None).fit_transform(df)
    assert list(result.columns) == ["col_c"]  # only the complete column survives


def test_int_threshold_drops_columns_at_or_above_count(engine):
    Handler, _, df = engine
    result = Handler(threshold=2).fit_transform(df)  # only col_a has >= 2 missing
    assert set(result.columns) == {"col_b", "col_c"}


def test_float_threshold_drops_columns_at_or_above_ratio(engine):
    Handler, _, df = engine
    result = Handler(threshold=0.4).fit_transform(df)  # col_a is 40% missing
    assert set(result.columns) == {"col_b", "col_c"}


# --- lifecycle / error paths ------------------------------------------------

def test_transform_before_fit_raises(engine):
    Handler, _, df = engine
    with pytest.raises(ValueError, match="No columns to delete"):
        Handler(column="col_a").transform(df)


def test_transform_with_nothing_to_delete_raises(engine):
    Handler, make, _ = engine
    complete = make({"x": [1.0, 2.0], "y": [3.0, 4.0]})
    with pytest.raises(ValueError, match="No columns to delete"):
        Handler(threshold=None).fit(complete).transform(complete)


def test_fit_returns_self(engine):
    Handler, _, df = engine
    deleter = Handler(column="col_a")
    assert deleter.fit(df) is deleter


def test_does_not_mutate_input(engine):
    Handler, _, df = engine
    original_columns = list(df.columns)
    Handler(column="col_a").fit_transform(df)
    assert list(df.columns) == original_columns
