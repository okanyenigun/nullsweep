from .pandas_lr import MarLRPandas
from ...utils.optional import import_optional_module


class MarLRPolars(MarLRPandas):
    """
    Polars MAR detector.

    The logistic-regression screen (including one-hot categorical handling and
    the optional multivariable model) is implemented once in :class:`MarLRPandas`.
    Polars frames are converted to pandas here so that single source of truth is
    reused, matching how the ML imputers bridge Polars to pandas.
    """

    def __init__(self, df, feature: str, **kwargs):
        import_optional_module("polars", "polars", "Polars support")
        super().__init__(df.to_pandas(), feature, **kwargs)
