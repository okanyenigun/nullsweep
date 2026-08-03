import pandas as pd
import polars as pl
from typing import TypeAlias, Union

# A NullSweep operation accepts either a pandas or a Polars DataFrame. Expressing
# this union — rather than `Any` — gives users and IDEs the real contract.
DataType: TypeAlias = Union[pd.DataFrame, pl.DataFrame]

UNSUPPORTED_FRAME_MESSAGE = (
    "Unsupported data type. Please provide a pandas or Polars DataFrame."
)


def get_engine(df: DataType) -> str:
    """
    Determine the engine type of the provided DataFrame.

    Args:
        df (DataType): The DataFrame whose engine type is to be determined.

    Raises:
        TypeError: If 'df' is None.
        TypeError: If 'df' is not a pandas or Polars DataFrame.

    Returns:
        str: The engine type of the DataFrame, either "pandas" or "polars".
    """
    if df is None:
        raise TypeError("'df' must not be None.")
    if isinstance(df, pd.DataFrame):
        return "pandas"
    if isinstance(df, pl.DataFrame):
        return "polars"
    raise TypeError(f"{UNSUPPORTED_FRAME_MESSAGE} Sent: {type(df)}")
