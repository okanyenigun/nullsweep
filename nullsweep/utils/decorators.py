import functools
from importlib import import_module

import pandas as pd


def _try_import(module_path: str):
    try:
        return import_module(module_path)
    except ImportError:
        return None


def _optional_types():
    pl = _try_import("polars")

    return {
        "pl": pl,
        "PolarsDataFrame": getattr(pl, "DataFrame", None) if pl else None,
        "PolarsSeries": getattr(pl, "Series", None) if pl else None,
    }


def _is_instance(value, cls):
    return cls is not None and isinstance(value, cls)


def to_pandas(func):
    """
    Convert optional Polars dataframes to pandas for pandas-based helpers.

    Polars is inspected lazily, so importing NullSweep does not require it.
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        optional = _optional_types()
        orig_type = None

        new_args = []
        for arg in args:
            if _is_instance(arg, optional["PolarsDataFrame"]):
                new_args.append(arg.to_pandas())
                if orig_type is None:
                    orig_type = "polars"
            else:
                new_args.append(arg)

        new_kwargs = {}
        for key, val in kwargs.items():
            if _is_instance(val, optional["PolarsDataFrame"]):
                new_kwargs[key] = val.to_pandas()
                if orig_type is None:
                    orig_type = "polars"
            else:
                new_kwargs[key] = val

        result = func(*new_args, **new_kwargs)

        if orig_type == "polars":
            pl = optional["pl"]
            if isinstance(result, pd.DataFrame):
                return pl.DataFrame(result)
            if isinstance(result, pd.Series):
                return pl.Series(result)
            if isinstance(result, (list, tuple)):
                return type(result)(
                    pl.DataFrame(r) if isinstance(r, pd.DataFrame) else
                    pl.Series(r) if isinstance(r, pd.Series) else r
                    for r in result
                )

        return result

    return wrapper


def series_to_pandas(func):
    """
    Convert optional Polars series to pandas for pandas-based helpers.
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        optional = _optional_types()
        orig_type = None

        new_args = []
        for arg in args:
            if _is_instance(arg, optional["PolarsSeries"]):
                new_args.append(arg.to_pandas())
                if orig_type is None:
                    orig_type = "polars"
            else:
                new_args.append(arg)

        new_kwargs = {}
        for key, val in kwargs.items():
            if _is_instance(val, optional["PolarsSeries"]):
                new_kwargs[key] = val.to_pandas()
                if orig_type is None:
                    orig_type = "polars"
            else:
                new_kwargs[key] = val

        result = func(*new_args, **new_kwargs)

        if orig_type == "polars":
            pl = optional["pl"]
            if isinstance(result, pd.Series):
                return pl.Series(result)
            if isinstance(result, pd.DataFrame):
                return pl.DataFrame(result)
            if isinstance(result, (list, tuple)):
                return type(result)(
                    pl.Series(r) if isinstance(r, pd.Series) else
                    pl.DataFrame(r) if isinstance(r, pd.DataFrame) else r
                    for r in result
                )

        return result

    return wrapper
