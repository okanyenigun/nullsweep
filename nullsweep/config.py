import pandas as pd
from typing import TYPE_CHECKING, Any, TypeAlias, Union

if TYPE_CHECKING:
    # Imported for type checking only so that importing NullSweep never requires
    # Polars. The forward reference below keeps the runtime alias usable even when
    # Polars is not installed (the string is never resolved at runtime).
    import polars as pl


# A NullSweep operation accepts a pandas DataFrame (always available) or a Polars
# DataFrame (optional `polars` extra). Expressing this union — rather than `Any` —
# gives users and IDEs the real "pandas-or-polars" contract.
DataType: TypeAlias = Union[pd.DataFrame, "pl.DataFrame"]


def get_dataframe_engine(df: Any) -> str:
    """
    Return the dataframe engine name used by NullSweep's factories.

    Pandas is the default and only required engine. Polars is optional and
    loaded lazily when a matching object is used.
    """
    if isinstance(df, pd.DataFrame):
        return "pandas"

    module_root = type(df).__module__.split(".")[0]

    if module_root == "polars":
        return "polars"

    raise TypeError(
        "Unsupported data type. Please provide a pandas DataFrame or install "
        "the `polars` optional extra for Polars dataframes. "
        f"Sent: {type(df)}"
    )


def is_supported_dataframe(df: Any) -> bool:
    try:
        get_dataframe_engine(df)
    except TypeError:
        return False
    return True
