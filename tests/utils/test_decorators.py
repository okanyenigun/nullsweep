"""Tests for to_pandas, series_to_pandas, _try_import, _is_instance, _optional_types."""

import pandas as pd
import polars as pl
import pytest

from nullsweep.utils.decorators import (
    _is_instance,
    _optional_types,
    _try_import,
    series_to_pandas,
    to_pandas,
)


# ===========================================================================
# _try_import
# ===========================================================================


class TestTryImport:
    def test_returns_module_for_valid_module(self):
        mod = _try_import("os")
        assert mod is not None
        assert hasattr(mod, "path")

    def test_returns_none_for_nonexistent_module(self):
        result = _try_import("_does_not_exist_xyz_abc_123")
        assert result is None

    def test_returns_none_for_deeply_nonexistent_module(self):
        result = _try_import("a.b.c.d.e.f.not_real")
        assert result is None


# ===========================================================================
# _is_instance
# ===========================================================================


class TestIsInstance:
    def test_returns_false_when_cls_is_none(self):
        assert _is_instance("anything", None) is False
        assert _is_instance(42, None) is False
        assert _is_instance(None, None) is False

    def test_returns_true_for_correct_type(self):
        assert _is_instance(42, int) is True
        assert _is_instance("hello", str) is True

    def test_returns_false_for_wrong_type(self):
        assert _is_instance("hello", int) is False
        assert _is_instance([], dict) is False


# ===========================================================================
# _optional_types
# ===========================================================================


class TestOptionalTypes:
    def test_returns_dict_with_expected_keys(self):
        result = _optional_types()
        assert "pl" in result
        assert "PolarsDataFrame" in result
        assert "PolarsSeries" in result

    def test_polars_types_are_not_none_when_polars_installed(self):
        result = _optional_types()
        # Polars is a test dependency so all values should be populated
        assert result["pl"] is not None
        assert result["PolarsDataFrame"] is not None
        assert result["PolarsSeries"] is not None


# ===========================================================================
# to_pandas — callable guard
# ===========================================================================


class TestToPandasCallableGuard:
    def test_none_raises_type_error(self):
        with pytest.raises(TypeError, match="to_pandas\\(\\) requires a callable"):
            to_pandas(None)

    def test_integer_raises_type_error(self):
        with pytest.raises(TypeError, match="to_pandas\\(\\) requires a callable"):
            to_pandas(42)

    def test_string_raises_type_error(self):
        with pytest.raises(TypeError, match="to_pandas\\(\\) requires a callable"):
            to_pandas("not_a_function")

    def test_list_raises_type_error(self):
        with pytest.raises(TypeError, match="to_pandas\\(\\) requires a callable"):
            to_pandas([])

    def test_callable_class_is_accepted(self):
        class Callable:
            def __call__(self, df):
                return df

        decorated = to_pandas(Callable())
        assert callable(decorated)

    def test_regular_function_is_accepted(self):
        @to_pandas
        def func(df):
            return df

        assert callable(func)

    def test_preserves_function_name(self):
        @to_pandas
        def my_function(df):
            return df

        assert my_function.__name__ == "my_function"

    def test_preserves_function_docstring(self):
        @to_pandas
        def my_function(df):
            """My docstring."""
            return df

        assert my_function.__doc__ == "My docstring."


# ===========================================================================
# to_pandas — argument conversion
# ===========================================================================


class TestToPandasArgConversion:
    def test_polars_df_positional_arg_is_converted_to_pandas(self):
        received = {}

        @to_pandas
        def capture(df):
            received["type"] = type(df)
            return df

        capture(pl.DataFrame({"a": [1, 2]}))
        assert received["type"] is pd.DataFrame

    def test_pandas_df_positional_arg_passes_through(self):
        received = {}

        @to_pandas
        def capture(df):
            received["type"] = type(df)
            return df

        pd_df = pd.DataFrame({"a": [1, 2]})
        capture(pd_df)
        assert received["type"] is pd.DataFrame

    def test_non_dataframe_positional_arg_passes_through(self):
        received = {}

        @to_pandas
        def capture(x):
            received["val"] = x
            return x

        capture(99)
        assert received["val"] == 99

    def test_polars_df_kwarg_is_converted_to_pandas(self):
        received = {}

        @to_pandas
        def capture(df=None):
            received["type"] = type(df)
            return df

        capture(df=pl.DataFrame({"a": [1, 2]}))
        assert received["type"] is pd.DataFrame

    def test_pandas_df_kwarg_passes_through(self):
        received = {}

        @to_pandas
        def capture(df=None):
            received["type"] = type(df)
            return df

        pd_df = pd.DataFrame({"a": [1, 2]})
        capture(df=pd_df)
        assert received["type"] is pd.DataFrame

    def test_mixed_args_only_polars_converted(self):
        received = {}

        @to_pandas
        def capture(polars_df, scalar, pandas_df):
            received["polars_df_type"] = type(polars_df)
            received["scalar"] = scalar
            received["pandas_df_type"] = type(pandas_df)
            return polars_df

        pd_df = pd.DataFrame({"b": [1]})
        capture(pl.DataFrame({"a": [1]}), 42, pd_df)
        assert received["polars_df_type"] is pd.DataFrame
        assert received["scalar"] == 42
        assert received["pandas_df_type"] is pd.DataFrame

    def test_multiple_polars_df_args_all_converted(self):
        received = {}

        @to_pandas
        def capture(df1, df2):
            received["df1_type"] = type(df1)
            received["df2_type"] = type(df2)
            return df1

        capture(pl.DataFrame({"a": [1]}), pl.DataFrame({"b": [2]}))
        assert received["df1_type"] is pd.DataFrame
        assert received["df2_type"] is pd.DataFrame

    def test_polars_series_positional_arg_is_not_converted(self):
        """to_pandas only converts Polars DataFrames, not Series."""
        received = {}

        @to_pandas
        def capture(s):
            received["type"] = type(s)
            return s

        import polars as pl

        capture(pl.Series("a", [1, 2, 3]))
        assert received["type"] is pl.Series


# ===========================================================================
# to_pandas — result back-conversion
# ===========================================================================


class TestToPandasResultConversion:
    def test_pd_dataframe_result_converted_to_polars_when_input_was_polars(self):
        @to_pandas
        def func(df):
            return df  # returns pd.DataFrame after auto-conversion

        result = func(pl.DataFrame({"a": [1, 2]}))
        assert isinstance(result, pl.DataFrame)

    def test_pd_series_result_converted_to_polars_series(self):
        @to_pandas
        def func(df):
            return df["a"]  # pd.Series

        result = func(pl.DataFrame({"a": [1, 2]}))
        assert isinstance(result, pl.Series)

    def test_scalar_result_not_converted(self):
        @to_pandas
        def func(df):
            return len(df)

        result = func(pl.DataFrame({"a": [1, 2, 3]}))
        assert result == 3
        assert isinstance(result, int)

    def test_list_of_pd_dataframes_converted_to_list_of_polars_dfs(self):
        @to_pandas
        def func(df):
            return [df, df]

        result = func(pl.DataFrame({"a": [1]}))
        assert isinstance(result, list)
        assert all(isinstance(r, pl.DataFrame) for r in result)

    def test_tuple_of_pd_dataframes_converted_to_tuple_of_polars_dfs(self):
        @to_pandas
        def func(df):
            return (df, df)

        result = func(pl.DataFrame({"a": [1]}))
        assert isinstance(result, tuple)
        assert all(isinstance(r, pl.DataFrame) for r in result)

    def test_list_with_mixed_types_converted_selectively(self):
        @to_pandas
        def func(df):
            return [df, df["a"], 42]

        result = func(pl.DataFrame({"a": [1, 2]}))
        assert isinstance(result, list)
        assert isinstance(result[0], pl.DataFrame)
        assert isinstance(result[1], pl.Series)
        assert result[2] == 42

    def test_empty_list_result_stays_empty_list(self):
        @to_pandas
        def func(df):
            return []

        result = func(pl.DataFrame({"a": [1]}))
        assert result == []

    def test_pd_dataframe_result_not_converted_when_input_was_pandas(self):
        @to_pandas
        def func(df):
            return df

        pd_df = pd.DataFrame({"a": [1, 2]})
        result = func(pd_df)
        assert isinstance(result, pd.DataFrame)

    def test_result_not_converted_when_no_polars_input(self):
        @to_pandas
        def func(x):
            return pd.DataFrame({"a": [x]})

        result = func(5)
        assert isinstance(result, pd.DataFrame)


# ===========================================================================
# series_to_pandas — callable guard
# ===========================================================================


class TestSeriesToPandasCallableGuard:
    def test_none_raises_type_error(self):
        with pytest.raises(
            TypeError, match="series_to_pandas\\(\\) requires a callable"
        ):
            series_to_pandas(None)

    def test_integer_raises_type_error(self):
        with pytest.raises(
            TypeError, match="series_to_pandas\\(\\) requires a callable"
        ):
            series_to_pandas(42)

    def test_string_raises_type_error(self):
        with pytest.raises(
            TypeError, match="series_to_pandas\\(\\) requires a callable"
        ):
            series_to_pandas("not_a_function")

    def test_dict_raises_type_error(self):
        with pytest.raises(
            TypeError, match="series_to_pandas\\(\\) requires a callable"
        ):
            series_to_pandas({})

    def test_regular_function_is_accepted(self):
        @series_to_pandas
        def func(s):
            return s

        assert callable(func)

    def test_preserves_function_name(self):
        @series_to_pandas
        def my_series_func(s):
            return s

        assert my_series_func.__name__ == "my_series_func"


# ===========================================================================
# series_to_pandas — argument conversion
# ===========================================================================


class TestSeriesToPandasArgConversion:
    def test_polars_series_converted_to_pandas_series(self):
        received = {}

        @series_to_pandas
        def capture(s):
            received["type"] = type(s)
            return s

        capture(pl.Series("a", [1, 2, 3]))
        assert received["type"] is pd.Series

    def test_pandas_series_passes_through(self):
        received = {}

        @series_to_pandas
        def capture(s):
            received["type"] = type(s)
            return s

        capture(pd.Series([1, 2, 3]))
        assert received["type"] is pd.Series

    def test_polars_dataframe_is_not_converted(self):
        """series_to_pandas only handles Series, not DataFrames."""
        received = {}

        @series_to_pandas
        def capture(df):
            received["type"] = type(df)
            return df

        capture(pl.DataFrame({"a": [1, 2]}))
        assert received["type"] is pl.DataFrame

    def test_non_series_arg_passes_through(self):
        received = {}

        @series_to_pandas
        def capture(x):
            received["val"] = x
            return x

        capture(42)
        assert received["val"] == 42

    def test_polars_series_kwarg_is_converted(self):
        received = {}

        @series_to_pandas
        def capture(s=None):
            received["type"] = type(s)
            return s

        capture(s=pl.Series("a", [1, 2, 3]))
        assert received["type"] is pd.Series

    def test_multiple_polars_series_all_converted(self):
        received = {}

        @series_to_pandas
        def capture(s1, s2):
            received["s1_type"] = type(s1)
            received["s2_type"] = type(s2)
            return s1

        capture(pl.Series("a", [1]), pl.Series("b", [2]))
        assert received["s1_type"] is pd.Series
        assert received["s2_type"] is pd.Series


# ===========================================================================
# series_to_pandas — result back-conversion
# ===========================================================================


class TestSeriesToPandasResultConversion:
    def test_pd_series_result_converted_to_polars_series(self):
        @series_to_pandas
        def func(s):
            return s

        result = func(pl.Series("a", [1, 2, 3]))
        assert isinstance(result, pl.Series)

    def test_pd_dataframe_result_converted_to_polars_dataframe(self):
        @series_to_pandas
        def func(s):
            return s.to_frame()

        result = func(pl.Series("a", [1, 2, 3]))
        assert isinstance(result, pl.DataFrame)

    def test_scalar_result_not_converted(self):
        @series_to_pandas
        def func(s):
            return len(s)

        result = func(pl.Series("a", [10, 20, 30]))
        assert result == 3

    def test_list_of_series_converted(self):
        @series_to_pandas
        def func(s):
            return [s, s]

        result = func(pl.Series("a", [1, 2]))
        assert isinstance(result, list)
        assert all(isinstance(r, pl.Series) for r in result)

    def test_tuple_of_series_converted(self):
        @series_to_pandas
        def func(s):
            return (s, s)

        result = func(pl.Series("a", [1, 2]))
        assert isinstance(result, tuple)
        assert all(isinstance(r, pl.Series) for r in result)

    def test_result_not_converted_when_input_was_pandas(self):
        @series_to_pandas
        def func(s):
            return s

        pd_s = pd.Series([1, 2, 3])
        result = func(pd_s)
        assert isinstance(result, pd.Series)

    def test_empty_list_result_stays_empty(self):
        @series_to_pandas
        def func(s):
            return []

        result = func(pl.Series("a", [1]))
        assert result == []
