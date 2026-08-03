"""Tests for the pandas and Polars missing-indicator handlers."""

import pandas as pd
import polars as pl
import pytest

from nullsweep.flag.pandas_engine.indicator import MissingIndicatorPandas
from nullsweep.flag.polars_engine.indicator import MissingIndicatorPolars


DATA = {
    "has_nulls": [1.0, None, 3.0],
    "also_null": [None, 2.0, None],
    "complete": ["a", "b", "c"],
}

ENGINES = [
    pytest.param((MissingIndicatorPandas, pd.DataFrame), id="pandas"),
    pytest.param((MissingIndicatorPolars, pl.DataFrame), id="polars"),
]


@pytest.fixture(params=ENGINES)
def engine(request):
    Handler, make = request.param
    return Handler, make, make(DATA)


def _values(df, column):
    """Return column values as a plain list for either engine."""
    return df[column].to_list()


@pytest.mark.parametrize(
    "Handler", [MissingIndicatorPandas, MissingIndicatorPolars]
)
class TestConstructorValidation:
    def test_non_string_suffix_raises_type_error(self, Handler):
        with pytest.raises(TypeError, match="suffix must be a string"):
            Handler(indicator_column_suffix=1)

    @pytest.mark.parametrize("bad", [0, "yes", None])
    def test_non_boolean_include_all_columns_raises_type_error(self, Handler, bad):
        with pytest.raises(TypeError, match="must be a boolean"):
            Handler(include_all_columns=bad)


def test_default_adds_indicators_only_for_columns_with_nulls(engine):
    Handler, _, df = engine

    result = Handler().fit_transform(df)

    assert list(result.columns) == [
        "has_nulls",
        "also_null",
        "complete",
        "has_nulls_missing",
        "also_null_missing",
    ]
    assert _values(result, "has_nulls_missing") == [0, 1, 0]
    assert _values(result, "also_null_missing") == [1, 0, 1]


def test_include_all_columns_adds_zero_indicator_for_complete_column(engine):
    Handler, _, df = engine

    result = Handler(include_all_columns=True).fit_transform(df)

    assert "complete_missing" in result.columns
    assert _values(result, "complete_missing") == [0, 0, 0]


def test_explicit_single_column_is_supported(engine):
    Handler, _, df = engine

    result = Handler(column="complete").fit_transform(df)

    assert list(result.columns) == [
        "has_nulls",
        "also_null",
        "complete",
        "complete_missing",
    ]
    assert _values(result, "complete_missing") == [0, 0, 0]


def test_explicit_iterable_and_custom_suffix_are_supported(engine):
    Handler, _, df = engine

    result = Handler(
        column=("also_null", "has_nulls"),
        indicator_column_suffix="_is_na",
    ).fit_transform(df)

    assert list(result.columns[-2:]) == ["also_null_is_na", "has_nulls_is_na"]
    assert _values(result, "also_null_is_na") == [1, 0, 1]
    assert _values(result, "has_nulls_is_na") == [0, 1, 0]


def test_include_all_columns_does_not_override_explicit_columns(engine):
    Handler, _, df = engine

    result = Handler(
        column="has_nulls", include_all_columns=True
    ).fit_transform(df)

    assert result.columns[-1] == "has_nulls_missing"
    assert "complete_missing" not in result.columns


def test_fit_records_targets_and_returns_self(engine):
    Handler, _, df = engine
    indicator = Handler()

    returned = indicator.fit(df)

    assert returned is indicator
    assert indicator.target_columns == ["has_nulls", "also_null"]
    assert indicator.indicator_column_names == [
        "has_nulls_missing",
        "also_null_missing",
    ]


def test_unknown_explicit_column_raises_value_error(engine):
    Handler, _, df = engine

    with pytest.raises(ValueError, match=r"\['ghost'\].*not found"):
        Handler(column=["has_nulls", "ghost"]).fit(df)


def test_existing_indicator_name_is_rejected_during_fit(engine):
    Handler, make, _ = engine
    df = make({"value": [1.0, None], "value_missing": [0, 1]})

    with pytest.raises(ValueError, match="already exist"):
        Handler(column="value").fit(df)


def test_existing_indicator_name_is_rejected_during_transform(engine):
    Handler, make, _ = engine
    training = make({"value": [1.0, None]})
    indicator = Handler(column="value").fit(training)
    transform_df = make({"value": [None, 2.0], "value_missing": [1, 0]})

    with pytest.raises(ValueError, match="already exist"):
        indicator.transform(transform_df)


def test_transform_before_fit_raises_value_error(engine):
    Handler, _, df = engine

    with pytest.raises(ValueError, match="has not been fitted"):
        Handler().transform(df)


def test_complete_frame_adds_no_indicators_by_default(engine):
    Handler, make, _ = engine
    df = make({"a": [1, 2], "b": ["x", "y"]})

    result = Handler().fit_transform(df)

    assert list(result.columns) == ["a", "b"]


def test_transform_does_not_mutate_input(engine):
    Handler, _, df = engine
    original_columns = list(df.columns)

    Handler(column="has_nulls").fit_transform(df)

    assert list(df.columns) == original_columns
