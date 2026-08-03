"""Tests for SimpleImputeFactory."""

import pandas as pd
import polars as pl
import pytest

from nullsweep.impute.single.factory import SimpleImputeFactory
from nullsweep.impute.single.pandas_engine.manager import SingleImputationPandas
from nullsweep.impute.single.polars_engine.manager import SingleImputationPolars


@pytest.fixture
def pdf():
    return pd.DataFrame({"a": [1.0, None]})


@pytest.fixture
def pldf():
    return pl.DataFrame({"a": [1.0, None]})


UNSUPPORTED = [[1, 2, 3], {"a": 1}, "frame", 42]


class TestSimpleImputeFactory:
    def test_dispatches_pandas(self, pdf):
        assert SimpleImputeFactory().get_handler(pdf) is SingleImputationPandas

    def test_dispatches_polars(self, pldf):
        assert SimpleImputeFactory().get_handler(pldf) is SingleImputationPolars

    def test_registry_has_both_engines(self):
        assert set(SimpleImputeFactory().registry) == {"pandas", "polars"}

    def test_none_raises_type_error(self):
        with pytest.raises(TypeError, match="must not be None"):
            SimpleImputeFactory().get_handler(None)

    @pytest.mark.parametrize("bad", UNSUPPORTED)
    def test_unsupported_input_raises_type_error(self, bad):
        with pytest.raises(TypeError):
            SimpleImputeFactory().get_handler(bad)

    def test_returns_class_not_instance_pandas(self, pdf):
        handler = SimpleImputeFactory().get_handler(pdf)
        assert isinstance(handler, type)

    def test_returns_class_not_instance_polars(self, pldf):
        handler = SimpleImputeFactory().get_handler(pldf)
        assert isinstance(handler, type)

    def test_returned_pandas_class_is_instantiable(self, pdf):
        handler_cls = SimpleImputeFactory().get_handler(pdf)
        obj = handler_cls(impute_strategy="mean", column="a")
        assert obj is not None

    def test_returned_polars_class_is_instantiable(self, pldf):
        handler_cls = SimpleImputeFactory().get_handler(pldf)
        obj = handler_cls(impute_strategy="mean", column="a")
        assert obj is not None
