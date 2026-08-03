"""Tests for config.get_engine."""

import pandas as pd
import polars as pl
import pytest

from nullsweep.config import get_engine


class TestGetEngine:
    def test_none_raises_type_error(self):
        with pytest.raises(TypeError, match="must not be None"):
            get_engine(None)

    def test_pandas_dataframe_returns_pandas(self):
        assert get_engine(pd.DataFrame({"a": [1, 2]})) == "pandas"

    def test_polars_dataframe_returns_polars(self):
        assert get_engine(pl.DataFrame({"a": [1, 2]})) == "polars"

    def test_empty_pandas_dataframe_returns_pandas(self):
        assert get_engine(pd.DataFrame()) == "pandas"

    def test_empty_polars_dataframe_returns_polars(self):
        assert get_engine(pl.DataFrame()) == "polars"

    def test_list_raises_type_error(self):
        with pytest.raises(TypeError):
            get_engine([[1, 2], [3, 4]])

    def test_dict_raises_type_error(self):
        with pytest.raises(TypeError):
            get_engine({"a": [1, 2]})

    def test_string_raises_type_error(self):
        with pytest.raises(TypeError):
            get_engine("not_a_dataframe")

    def test_integer_raises_type_error(self):
        with pytest.raises(TypeError):
            get_engine(42)

    def test_return_is_string(self):
        assert isinstance(get_engine(pd.DataFrame()), str)

    def test_return_value_in_known_set(self):
        for df in [pd.DataFrame(), pl.DataFrame()]:
            assert get_engine(df) in {"pandas", "polars"}
