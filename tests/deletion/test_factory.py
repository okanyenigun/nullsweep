"""Tests for the deletion factories ``ColumnDeleterFactory`` and
``ListWiseDeleterFactory``.

Each maps a DataFrame's engine to the matching handler *class* (the router
instantiates it later), and rejects unsupported inputs via ``get_engine``.
"""
import pandas as pd
import polars as pl
import pytest

from nullsweep.deletion.factory import ColumnDeleterFactory, ListWiseDeleterFactory
from nullsweep.deletion.pandas_engine.column import ColumnDeleterPandas
from nullsweep.deletion.polars_engine.column import ColumnDeleterPolars
from nullsweep.deletion.pandas_engine.listwise import ListWiseDeleterPandas
from nullsweep.deletion.polars_engine.listwise import ListWiseDeleterPolars


@pytest.fixture
def pdf():
    return pd.DataFrame({"a": [1.0, None]})


@pytest.fixture
def pldf():
    return pl.DataFrame({"a": [1.0, None]})


UNSUPPORTED = [[1, 2, 3], {"a": 1}, None, "frame"]


class TestColumnDeleterFactory:
    def test_dispatches_pandas(self, pdf):
        assert ColumnDeleterFactory().get_handler(pdf) is ColumnDeleterPandas

    def test_dispatches_polars(self, pldf):
        assert ColumnDeleterFactory().get_handler(pldf) is ColumnDeleterPolars

    def test_registry_has_both_engines(self):
        assert set(ColumnDeleterFactory().registry) == {"pandas", "polars"}

    @pytest.mark.parametrize("bad", UNSUPPORTED)
    def test_unsupported_input_raises_type_error(self, bad):
        with pytest.raises(TypeError):
            ColumnDeleterFactory().get_handler(bad)


class TestListWiseDeleterFactory:
    def test_dispatches_pandas(self, pdf):
        assert ListWiseDeleterFactory().get_handler(pdf) is ListWiseDeleterPandas

    def test_dispatches_polars(self, pldf):
        assert ListWiseDeleterFactory().get_handler(pldf) is ListWiseDeleterPolars

    def test_registry_has_both_engines(self):
        assert set(ListWiseDeleterFactory().registry) == {"pandas", "polars"}

    @pytest.mark.parametrize("bad", UNSUPPORTED)
    def test_unsupported_input_raises_type_error(self, bad):
        with pytest.raises(TypeError):
            ListWiseDeleterFactory().get_handler(bad)
