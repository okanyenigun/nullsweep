import pandas as pd
import pytest

from nullsweep.api import impute_nulls
from nullsweep.deletion.pandas_engine.column import ColumnDeleterPandas
from nullsweep.deletion.pandas_engine.listwise import ListWiseDeleterPandas


def test_listwise_float_threshold_deletes_rows_equal_to_threshold():
    df = pd.DataFrame(
        {
            "a": [None, 1.0, None],
            "b": [2.0, 3.0, None],
        },
        index=["half_missing", "complete", "all_missing"],
    )

    result = ListWiseDeleterPandas(threshold=0.5).fit_transform(df)

    assert result.index.tolist() == ["complete"]


def test_listwise_integer_threshold_deletes_rows_equal_to_threshold():
    df = pd.DataFrame(
        {
            "a": [None, 1.0, None],
            "b": [2.0, 3.0, None],
        },
        index=["one_missing", "complete", "two_missing"],
    )

    result = ListWiseDeleterPandas(threshold=1).fit_transform(df)

    assert result.index.tolist() == ["complete"]


def test_delete_column_float_threshold_deletes_columns_equal_to_threshold():
    df = pd.DataFrame(
        {
            "half_missing": [None, 1.0],
            "complete": [2.0, 3.0],
            "all_missing": [None, None],
        }
    )

    result = ColumnDeleterPandas(threshold=0.5).fit_transform(df)

    assert result.columns.tolist() == ["complete"]


def test_delete_column_integer_threshold_deletes_columns_equal_to_threshold():
    df = pd.DataFrame(
        {
            "one_missing": [None, 1.0],
            "complete": [2.0, 3.0],
            "two_missing": [None, None],
        }
    )

    result = ColumnDeleterPandas(threshold=1).fit_transform(df)

    assert result.columns.tolist() == ["complete"]


def test_delete_column_default_still_deletes_columns_with_any_missingness():
    df = pd.DataFrame(
        {
            "has_missing": [None, 1.0],
            "complete": [2.0, 3.0],
        }
    )

    result = ColumnDeleterPandas().fit_transform(df)

    assert result.columns.tolist() == ["complete"]


def test_delete_column_explicit_columns_ignore_threshold():
    df = pd.DataFrame(
        {
            "drop_me": [1.0, 2.0],
            "keep_me": [None, 3.0],
        }
    )

    result = ColumnDeleterPandas(column="drop_me", threshold=0.5).fit_transform(df)

    assert result.columns.tolist() == ["keep_me"]


def test_delete_column_threshold_is_available_through_public_api_kwargs():
    df = pd.DataFrame(
        {
            "half_missing": [None, 1.0],
            "complete": [2.0, 3.0],
        }
    )

    result = impute_nulls(df, strategy="delete_column", threshold=0.5)

    assert result.columns.tolist() == ["complete"]


def test_delete_column_rejects_invalid_threshold():
    with pytest.raises(ValueError, match="between 0.0 and 1.0"):
        ColumnDeleterPandas(threshold=1.5)


def test_polars_delete_column_threshold_matches_pandas_boundary():
    pl = pytest.importorskip("polars")
    from nullsweep.deletion.polars_engine.column import ColumnDeleterPolars

    df = pl.DataFrame(
        {
            "half_missing": [None, 1.0],
            "complete": [2.0, 3.0],
        }
    )

    result = ColumnDeleterPolars(threshold=0.5).fit_transform(df)

    assert result.columns == ["complete"]
