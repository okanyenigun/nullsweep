from copy import deepcopy
from typing import Any, Dict, Iterable, Optional, Union
from .config import DataType


class NullSweepImputer:
    """
    Stateful, reusable missing-value imputer for train/test workflows.

    Unlike :func:`impute_nulls` — a one-shot fit-transform that recomputes
    everything from whatever frame it is handed — this class separates ``fit``
    from ``transform``. Statistics learned at ``fit`` time (column means,
    medians, modes, the KNN/MICE/regression models, and the per-column strategy
    chosen by ``"auto"``) come from the **training** frame only and are then
    applied unchanged to new data. This is what prevents the train/test leakage
    you would get by re-deriving fill values on the test set.

    It wraps exactly the same strategies as :func:`impute_nulls` and accepts the
    same arguments, so it is a drop-in, scikit-learn-style transformer for the
    statistical imputers (``mean``, ``median``, ``most_frequent``,
    ``least_frequent``, ``constant``, ``knn``, ``mice``, ``regression``).

    Notes:
        - Directional / interpolation strategies (``forwardfill``, ``backfill``,
          ``interpolate``) carry no cross-frame statistics — each frame is filled
          from its own values — so ``fit`` then ``transform`` on *different*
          frames simply fills each independently.
        - Structural strategies are single-frame by nature: ``flag`` and
          ``delete_column`` learn column sets on ``fit`` and can be re-applied,
          but ``listwise`` learns a per-row mask and therefore requires the same
          number of rows at ``transform`` time (use ``fit_transform`` for it).

    Args:
        column: Target column(s) to impute. A single name, an iterable of names,
            or ``None`` to select every column with missing values in the
            training frame. Mirrors :func:`impute_nulls`.
        strategy: The imputation strategy. Defaults to ``"auto"``.
        fill_value: Constant value for the ``"constant"`` strategy.
        strategy_params: Extra parameters for the underlying strategy.
        **kwargs: Handler-specific parameters (e.g. ``n_neighbors`` for ``knn``).

    Example:
        >>> imp = NullSweepImputer(column="income", strategy="mean").fit(train)
        >>> train_imputed = imp.transform(train)
        >>> test_imputed = imp.transform(test)  # filled with TRAIN's mean
    """

    def __init__(
        self,
        column: Optional[Union[Iterable, str]] = None,
        strategy: str = "auto",
        fill_value: Optional[Any] = None,
        strategy_params: Optional[Dict[str, Any]] = None,
        **kwargs,
    ):
        if not isinstance(strategy, str):
            raise TypeError(
                f"'strategy' must be a string, got {type(strategy).__name__}."
            )
        if not strategy.strip():
            raise ValueError("'strategy' must not be an empty string.")
        if strategy_params is not None and not isinstance(strategy_params, dict):
            raise TypeError(
                f"'strategy_params' must be a dict or None, "
                f"got {type(strategy_params).__name__}."
            )

        self.column = column
        self.strategy = strategy
        self.fill_value = fill_value
        self.strategy_params = strategy_params
        self._kwargs = dict(kwargs)
        self._operator = None

    def fit(self, df: DataType) -> "NullSweepImputer":
        """
        Learn imputation state from the training DataFrame.

        Args:
            df (DataType): The training pandas or Polars DataFrame.

        Returns:
            NullSweepImputer: The fitted instance (for chaining).
        """
        if df is None:
            raise TypeError("'df' must not be None.")

        from .factory import ImputeFactory

        operator = ImputeFactory().create_imputer(
            self.strategy,
            df,
            self.column,
            self.fill_value,
            self.strategy_params,
            **self._kwargs,
        )
        operator.fit(deepcopy(df))
        self._operator = operator
        return self

    def transform(self, df: DataType) -> DataType:
        """
        Apply the learned imputation to a DataFrame.

        Args:
            df (DataType): The DataFrame to impute (e.g. a held-out test set).

        Raises:
            RuntimeError: If called before :meth:`fit`.

        Returns:
            DataType: A new DataFrame with missing values imputed using the
            statistics learned at fit time. The input is not modified.
        """
        if df is None:
            raise TypeError("'df' must not be None.")
        if self._operator is None:
            raise RuntimeError(
                "NullSweepImputer is not fitted yet. Call 'fit' before 'transform'."
            )
        return self._operator.transform(deepcopy(df))

    def fit_transform(self, df: DataType) -> DataType:
        """
        Fit on ``df`` and return the imputed ``df`` in one step.

        Equivalent to ``impute_nulls`` for a single frame; use separate
        ``fit``/``transform`` calls when applying training statistics to new data.
        """
        self.fit(df)
        return self.transform(df)
