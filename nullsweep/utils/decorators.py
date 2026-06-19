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
    dd = _try_import("dask.dataframe")
    spark_sql = _try_import("pyspark.sql")

    return {
        "pl": pl,
        "dd": dd,
        "PolarsDataFrame": getattr(pl, "DataFrame", None) if pl else None,
        "PolarsSeries": getattr(pl, "Series", None) if pl else None,
        "DaskDataFrame": getattr(dd, "DataFrame", None) if dd else None,
        "DaskSeries": getattr(dd, "Series", None) if dd else None,
        "SparkDataFrame": getattr(spark_sql, "DataFrame", None) if spark_sql else None,
    }


def _is_instance(value, cls):
    return cls is not None and isinstance(value, cls)


def to_pandas(func):
    """
    Convert optional dataframe engines to pandas for pandas-based helpers.

    Optional engines are inspected lazily, so importing NullSweep does not
    require polars, dask, or pyspark.
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        optional = _optional_types()
        orig_type = None
        orig_nparts = None
        orig_spark_session = None

        new_args = []
        for arg in args:
            if _is_instance(arg, optional["PolarsDataFrame"]):
                new_args.append(arg.to_pandas())
                if orig_type is None:
                    orig_type = "polars"
            elif _is_instance(arg, optional["DaskDataFrame"]):
                orig_nparts = arg.npartitions
                new_args.append(arg.compute())
                if orig_type is None:
                    orig_type = "dask"
            elif _is_instance(arg, optional["SparkDataFrame"]):
                orig_spark_session = arg.sql_ctx.sparkSession
                new_args.append(arg.toPandas())
                if orig_type is None:
                    orig_type = "spark"
            else:
                new_args.append(arg)

        new_kwargs = {}
        for key, val in kwargs.items():
            if _is_instance(val, optional["PolarsDataFrame"]):
                new_kwargs[key] = val.to_pandas()
                if orig_type is None:
                    orig_type = "polars"
            elif _is_instance(val, optional["DaskDataFrame"]):
                orig_nparts = val.npartitions
                new_kwargs[key] = val.compute()
                if orig_type is None:
                    orig_type = "dask"
            elif _is_instance(val, optional["SparkDataFrame"]):
                orig_spark_session = val.sql_ctx.sparkSession
                new_kwargs[key] = val.toPandas()
                if orig_type is None:
                    orig_type = "spark"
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
        elif orig_type == "dask":
            dd = optional["dd"]
            if isinstance(result, pd.DataFrame):
                return dd.from_pandas(result, npartitions=orig_nparts)
            if isinstance(result, pd.Series):
                return dd.from_pandas(result, npartitions=orig_nparts)
            if isinstance(result, (list, tuple)):
                def _convert(r):
                    if isinstance(r, pd.DataFrame):
                        return dd.from_pandas(r, npartitions=orig_nparts)
                    if isinstance(r, pd.Series):
                        return dd.from_pandas(r, npartitions=orig_nparts)
                    return r
                return type(result)(_convert(r) for r in result)
        elif orig_type == "spark":
            if isinstance(result, pd.DataFrame):
                return orig_spark_session.createDataFrame(result)
            if isinstance(result, (list, tuple)):
                def _convert_spark(r):
                    if isinstance(r, pd.DataFrame):
                        return orig_spark_session.createDataFrame(r)
                    return r
                return type(result)(_convert_spark(r) for r in result)

        return result

    return wrapper


def series_to_pandas(func):
    """
    Convert optional series engines to pandas for pandas-based helpers.
    """
    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        optional = _optional_types()
        orig_type = None
        orig_nparts = None

        new_args = []
        for arg in args:
            if _is_instance(arg, optional["PolarsSeries"]):
                new_args.append(arg.to_pandas())
                if orig_type is None:
                    orig_type = "polars"
            elif _is_instance(arg, optional["DaskSeries"]):
                orig_nparts = arg.npartitions
                new_args.append(arg.compute())
                if orig_type is None:
                    orig_type = "dask"
            else:
                new_args.append(arg)

        new_kwargs = {}
        for key, val in kwargs.items():
            if _is_instance(val, optional["PolarsSeries"]):
                new_kwargs[key] = val.to_pandas()
                if orig_type is None:
                    orig_type = "polars"
            elif _is_instance(val, optional["DaskSeries"]):
                orig_nparts = val.npartitions
                new_kwargs[key] = val.compute()
                if orig_type is None:
                    orig_type = "dask"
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
        elif orig_type == "dask":
            dd = optional["dd"]
            if isinstance(result, pd.Series):
                return dd.from_pandas(result, npartitions=orig_nparts)
            if isinstance(result, pd.DataFrame):
                return dd.from_pandas(result, npartitions=orig_nparts)
            if isinstance(result, (list, tuple)):
                def _convert(r):
                    if isinstance(r, pd.Series):
                        return dd.from_pandas(r, npartitions=orig_nparts)
                    if isinstance(r, pd.DataFrame):
                        return dd.from_pandas(r, npartitions=orig_nparts)
                    return r
                return type(result)(_convert(r) for r in result)

        return result

    return wrapper
