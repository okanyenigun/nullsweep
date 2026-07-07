import pandas as pd
import polars as pl
from typing import TYPE_CHECKING, Any, TypeAlias, TypeVar, Union

DataType: TypeAlias = Union[pd.DataFrame, pl.DataFrame]


def get_engine(df: DataType) -> str:
    if isinstance(df, pd.DataFrame):
        return "pandas"
    if isinstance(df, pl.DataFrame):
        return "polars"
    raise TypeError(f"{UNSUPPORTED_FRAME_MESSAGE} Sent: {type(df)}")


if TYPE_CHECKING:
    # Imported for type checking only so that importing NullSweep never requires
    # Polars. The forward reference below keeps the runtime alias usable even when
    # Polars is not installed (the string is never resolved at runtime).
    import polars as pl


# A NullSweep operation accepts a pandas DataFrame (always available) or a Polars
# DataFrame (optional `polars` extra). Expressing this union — rather than `Any` —
# gives users and IDEs the real "pandas-or-polars" contract.


T = TypeVar("T")

UNSUPPORTED_FRAME_MESSAGE = (
    "Unsupported data type. Please provide a pandas DataFrame or install "
    "the `polars` optional extra for Polars dataframes."
)


def is_polars_dataframe(df: Any) -> bool:
    """
    Return True if ``df`` is a Polars DataFrame.

    Polars is imported only when ``df`` is not a pandas DataFrame, so importing
    NullSweep — or running it in a pandas-only install — never requires Polars.
    """
    if isinstance(df, pd.DataFrame):
        return False
    try:
        import polars as pl
    except ModuleNotFoundError:
        return False
    return isinstance(df, pl.DataFrame)


def dispatch_on_frame(df: Any, *, pandas: T, polars: T) -> T:
    """
    Select the pandas- or Polars-specific value for ``df``.

    Returns ``pandas`` for a pandas DataFrame, ``polars`` for a Polars DataFrame,
    and raises ``TypeError`` for anything else. This is how NullSweep picks a
    backend implementation without carrying an "engine" string around.
    """
    if isinstance(df, pd.DataFrame):
        return pandas
    if is_polars_dataframe(df):
        return polars
    raise TypeError(f"{UNSUPPORTED_FRAME_MESSAGE} Sent: {type(df)}")


def ensure_supported_frame(df: Any) -> None:
    """
    Raise ``TypeError`` unless ``df`` is a pandas or Polars DataFrame.

    Use at API boundaries to fail fast with a clear message before touching
    ``df``'s attributes.
    """
    dispatch_on_frame(df, pandas=None, polars=None)


def is_supported_dataframe(df: Any) -> bool:
    return isinstance(df, pd.DataFrame) or is_polars_dataframe(df)
