"""Tests for Structs utility class."""

import pandas as pd
import polars as pl
import pytest

from nullsweep.utils.structs import Structs


# ===========================================================================
# Structs.detect_series_type (pandas)
# ===========================================================================


class TestDetectSeriesType:
    def test_none_raises_type_error(self):
        with pytest.raises(TypeError, match="must not be None"):
            Structs.detect_series_type(None)

    def test_list_raises_type_error(self):
        with pytest.raises(TypeError, match="pandas Series"):
            Structs.detect_series_type([1, 2, 3])

    def test_polars_series_raises_type_error(self):
        with pytest.raises(TypeError, match="pandas Series"):
            Structs.detect_series_type(pl.Series([1, 2, 3]))

    def test_dataframe_raises_type_error(self):
        with pytest.raises(TypeError, match="pandas Series"):
            Structs.detect_series_type(pd.DataFrame({"a": [1]}))

    def test_int_raises_type_error(self):
        with pytest.raises(TypeError, match="pandas Series"):
            Structs.detect_series_type(42)

    def test_int64_series_returns_continuous(self):
        assert Structs.detect_series_type(pd.Series([1, 2, 3])) == "continuous"

    def test_float_series_returns_continuous(self):
        assert Structs.detect_series_type(pd.Series([1.0, 2.5, 3.7])) == "continuous"

    def test_numeric_series_with_nan_returns_continuous(self):
        assert Structs.detect_series_type(pd.Series([1.0, None, 3.0])) == "continuous"

    def test_string_series_returns_categorical(self):
        assert Structs.detect_series_type(pd.Series(["a", "b", "c"])) == "categorical"

    def test_object_series_returns_categorical(self):
        assert (
            Structs.detect_series_type(pd.Series([None, "a", 1], dtype=object))
            == "categorical"
        )

    def test_datetime_series_returns_date(self):
        s = pd.Series(pd.to_datetime(["2021-01-01", "2021-06-15"]))
        assert Structs.detect_series_type(s) == "date"

    def test_timedelta_series_returns_date(self):
        s = pd.Series(pd.to_timedelta(["1 days", "2 days"]))
        assert Structs.detect_series_type(s) == "date"

    def test_bool_series_returns_continuous(self):
        # bool is considered numeric by pandas
        assert (
            Structs.detect_series_type(pd.Series([True, False, True])) == "continuous"
        )

    def test_empty_float_series_returns_continuous(self):
        assert Structs.detect_series_type(pd.Series([], dtype=float)) == "continuous"

    def test_empty_object_series_returns_categorical(self):
        assert Structs.detect_series_type(pd.Series([], dtype=object)) == "categorical"

    def test_return_is_string(self):
        assert isinstance(Structs.detect_series_type(pd.Series([1])), str)

    def test_return_value_in_known_set(self):
        for s in [
            pd.Series([1.0]),
            pd.Series(["x"]),
            pd.Series(pd.to_datetime(["2020-01-01"])),
        ]:
            assert Structs.detect_series_type(s) in {
                "continuous",
                "categorical",
                "date",
            }


# ===========================================================================
# Structs.detect_series_type_polars
# ===========================================================================


class TestDetectSeriesTypePolars:
    def test_none_raises_type_error(self):
        with pytest.raises(TypeError, match="must not be None"):
            Structs.detect_series_type_polars(None)

    def test_pandas_series_raises_type_error(self):
        with pytest.raises(TypeError, match="Polars Series"):
            Structs.detect_series_type_polars(pd.Series([1, 2]))

    def test_polars_dataframe_raises_type_error(self):
        with pytest.raises(TypeError, match="Polars Series"):
            Structs.detect_series_type_polars(pl.DataFrame({"a": [1]}))

    def test_list_raises_type_error(self):
        with pytest.raises(TypeError, match="Polars Series"):
            Structs.detect_series_type_polars([1, 2, 3])

    def test_int_raises_type_error(self):
        with pytest.raises(TypeError, match="Polars Series"):
            Structs.detect_series_type_polars(99)

    def test_integer_series_returns_continuous(self):
        assert Structs.detect_series_type_polars(pl.Series([1, 2, 3])) == "continuous"

    def test_float_series_returns_continuous(self):
        assert Structs.detect_series_type_polars(pl.Series([1.0, 2.5])) == "continuous"

    def test_string_series_returns_categorical(self):
        assert (
            Structs.detect_series_type_polars(pl.Series(["a", "b", "c"]))
            == "categorical"
        )

    def test_categorical_series_returns_categorical(self):
        s = pl.Series(["x", "y", "x"]).cast(pl.Categorical)
        assert Structs.detect_series_type_polars(s) == "categorical"

    def test_datetime_series_returns_date(self):
        import datetime

        s = pl.Series([datetime.date(2021, 1, 1), datetime.date(2021, 6, 15)])
        assert Structs.detect_series_type_polars(s) == "date"

    def test_return_is_string(self):
        assert isinstance(Structs.detect_series_type_polars(pl.Series([1])), str)

    def test_return_value_in_known_set(self):
        for s in [pl.Series([1]), pl.Series(["a"])]:
            assert Structs.detect_series_type_polars(s) in {
                "continuous",
                "categorical",
                "date",
            }


# ===========================================================================
# Structs.get_class_init_params
# ===========================================================================


class TestGetClassInitParams:
    def test_none_raises_type_error(self):
        with pytest.raises(TypeError, match="must not be None"):
            Structs.get_class_init_params(None)

    def test_instance_raises_type_error(self):
        with pytest.raises(TypeError, match="must be a class"):
            Structs.get_class_init_params("not_a_class")

    def test_integer_raises_type_error(self):
        with pytest.raises(TypeError, match="must be a class"):
            Structs.get_class_init_params(42)

    def test_lambda_raises_type_error(self):
        with pytest.raises(TypeError, match="must be a class"):
            Structs.get_class_init_params(lambda x: x)

    def test_simple_class_extracts_params(self):
        class C:
            def __init__(self, a, b, c):
                pass

        params, accepts_kwargs = Structs.get_class_init_params(C)
        assert params == {"a", "b", "c"}
        assert accepts_kwargs is False

    def test_kwargs_class_sets_flag(self):
        class C:
            def __init__(self, a, **kwargs):
                pass

        params, accepts_kwargs = Structs.get_class_init_params(C)
        assert "a" in params
        assert accepts_kwargs is True

    def test_no_params_returns_empty_set(self):
        class C:
            def __init__(self):
                pass

        params, accepts_kwargs = Structs.get_class_init_params(C)
        assert params == set()
        assert accepts_kwargs is False

    def test_varargs_excluded_from_params(self):
        class C:
            def __init__(self, a, *args):
                pass

        params, _ = Structs.get_class_init_params(C)
        assert "a" in params
        assert "args" not in params

    def test_keyword_only_param_included(self):
        class C:
            def __init__(self, a, *args, b=1):
                pass

        params, _ = Structs.get_class_init_params(C)
        assert "a" in params
        assert "b" in params

    def test_self_excluded(self):
        class C:
            def __init__(self, x):
                pass

        params, _ = Structs.get_class_init_params(C)
        assert "self" not in params

    def test_returns_tuple_of_length_two(self):
        class C:
            def __init__(self):
                pass

        result = Structs.get_class_init_params(C)
        assert isinstance(result, tuple)
        assert len(result) == 2

    def test_params_is_set(self):
        class C:
            def __init__(self, a):
                pass

        params, _ = Structs.get_class_init_params(C)
        assert isinstance(params, set)

    def test_accepts_kwargs_is_bool(self):
        class C:
            def __init__(self):
                pass

        _, accepts_kwargs = Structs.get_class_init_params(C)
        assert isinstance(accepts_kwargs, bool)

    def test_default_values_included(self):
        class C:
            def __init__(self, a=10, b="hello"):
                pass

        params, _ = Structs.get_class_init_params(C)
        assert params == {"a", "b"}


# ===========================================================================
# Structs.filter_kwargs_for_class
# ===========================================================================


class TestFilterKwargsForClass:
    def test_none_cls_raises_type_error(self):
        with pytest.raises(TypeError, match="'cls' must not be None"):
            Structs.filter_kwargs_for_class(None, {})

    def test_none_params_raises_type_error(self):
        class C:
            def __init__(self):
                pass

        with pytest.raises(TypeError, match="'params' must not be None"):
            Structs.filter_kwargs_for_class(C, None)

    def test_string_cls_raises_type_error(self):
        with pytest.raises(TypeError, match="must be a class"):
            Structs.filter_kwargs_for_class("not_a_class", {})

    def test_list_params_raises_type_error(self):
        class C:
            def __init__(self):
                pass

        with pytest.raises(TypeError, match="'params' must be a dict"):
            Structs.filter_kwargs_for_class(C, [("a", 1)])

    def test_tuple_params_raises_type_error(self):
        class C:
            def __init__(self):
                pass

        with pytest.raises(TypeError, match="'params' must be a dict"):
            Structs.filter_kwargs_for_class(C, (("a", 1),))

    def test_filters_out_unknown_keys(self):
        class C:
            def __init__(self, a, b):
                pass

        result = Structs.filter_kwargs_for_class(C, {"a": 1, "b": 2, "unknown": 99})
        assert result == {"a": 1, "b": 2}

    def test_empty_params_returns_empty_dict(self):
        class C:
            def __init__(self, a, b):
                pass

        assert Structs.filter_kwargs_for_class(C, {}) == {}

    def test_no_matching_keys_returns_empty_dict(self):
        class C:
            def __init__(self, a):
                pass

        result = Structs.filter_kwargs_for_class(C, {"x": 1, "y": 2})
        assert result == {}

    def test_all_matching_keys_returned(self):
        class C:
            def __init__(self, a, b):
                pass

        result = Structs.filter_kwargs_for_class(C, {"a": 10, "b": 20})
        assert result == {"a": 10, "b": 20}

    def test_does_not_mutate_original_params(self):
        class C:
            def __init__(self, a):
                pass

        params = {"a": 1, "b": 2}
        Structs.filter_kwargs_for_class(C, params)
        assert "b" in params

    def test_values_preserved(self):
        class C:
            def __init__(self, a):
                pass

        result = Structs.filter_kwargs_for_class(C, {"a": [1, 2, 3]})
        assert result["a"] == [1, 2, 3]

    def test_returns_dict(self):
        class C:
            def __init__(self, a):
                pass

        assert isinstance(Structs.filter_kwargs_for_class(C, {"a": 1}), dict)
