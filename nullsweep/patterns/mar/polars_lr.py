import polars as pl
from .pandas_lr import MarLRPandas


class MarLRPolars(MarLRPandas):
    """
    Polars MAR detector.

    The logistic-regression screen (including one-hot categorical handling and
    the optional multivariable model) is implemented once in :class:`MarLRPandas`.
    Polars frames are converted to pandas here so that single source of truth is
    reused, matching how the ML imputers bridge Polars to pandas.
    """

    def __init__(self, df, feature: str, **kwargs):
        if not isinstance(df, pl.DataFrame):
            raise TypeError(f"Expected a Polars DataFrame, got {type(df).__name__}.")
        super().__init__(df.to_pandas(), feature, **kwargs)
