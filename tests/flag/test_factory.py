"""Tests for ``MissingIndicatorFactory`` engine dispatch."""

import pandas as pd
import polars as pl
import pytest

from nullsweep.flag.factory import MissingIndicatorFactory
from nullsweep.flag.pandas_engine.indicator import MissingIndicatorPandas
from nullsweep.flag.polars_engine.indicator import MissingIndicatorPolars


@pytest.fixture
def pdf():
    return pd.DataFrame({"a": [1.0, None]})


@pytest.fixture
def pldf():
    return pl.DataFrame({"a": [1.0, None]})


class TestMissingIndicatorFactory:
    def test_dispatches_pandas(self, pdf):
        assert MissingIndicatorFactory().get_handler(pdf) is MissingIndicatorPandas

    def test_dispatches_polars(self, pldf):
        assert MissingIndicatorFactory().get_handler(pldf) is MissingIndicatorPolars

    def test_registry_has_both_engines(self):
        assert set(MissingIndicatorFactory().registry) == {"pandas", "polars"}

    def test_none_input_raises_type_error(self):
        with pytest.raises(TypeError, match="must not be None"):
            MissingIndicatorFactory().get_handler(None)

    @pytest.mark.parametrize("bad", [[1, 2], {"a": 1}, "frame"])
    def test_unsupported_input_raises_type_error(self, bad):
        with pytest.raises(TypeError, match="Unsupported data type"):
            MissingIndicatorFactory().get_handler(bad)
