import pandas as pd
from typing import Any


DataType = Any


def get_dataframe_engine(df: Any) -> str:
    """
    Return the dataframe engine name used by NullSweep's factories.

    Pandas is the default and only required engine. Optional dataframe
    engines are detected by module name and loaded by their handlers only
    when a matching object is actually used.
    """
    if isinstance(df, pd.DataFrame):
        return "pandas"

    module_root = type(df).__module__.split(".")[0]

    if module_root == "polars":
        return "polars"

    if module_root in {"dask", "dask_expr"}:
        return "dask"

    if module_root in {"pyspark", "spark"}:
        return "pyspark"

    raise TypeError(
        "Unsupported data type. Please provide a pandas DataFrame or install "
        "the matching optional extra for polars, dask, or spark dataframes. "
        f"Sent: {type(df)}"
    )


def is_supported_dataframe(df: Any) -> bool:
    try:
        get_dataframe_engine(df)
    except TypeError:
        return False
    return True
