import warnings
from typing import Any, Dict, Iterable, Optional, Union
from .bases.handler import AHandler
from .config import DataType
from .deletion.factory import ColumnDeleterFactory, ListWiseDeleterFactory
from .flag.factory import MissingIndicatorFactory
from .impute.multi.knn.factory import KnnFactory
from .impute.multi.mice.factory import MiceFactory
from .impute.multi.regression.factory import RegressionFactory
from .impute.single.factory import SimpleImputeFactory
from .utils.structs import Structs


class ImputeFactory:
    """
    Factory class to create imputers based on the specified strategy.
    """

    def __init__(self):
        self._methods = {
            "delete_column": ColumnDeleterFactory,
            "listwise": ListWiseDeleterFactory,
            "flag": MissingIndicatorFactory,
            "knn": KnnFactory,
            "mice": MiceFactory,
            "regression": RegressionFactory,
            "mean": SimpleImputeFactory,
            "median": SimpleImputeFactory,
            "most_frequent": SimpleImputeFactory,
            "least_frequent": SimpleImputeFactory,
            "constant": SimpleImputeFactory,
            "interpolate": SimpleImputeFactory,
            "backfill": SimpleImputeFactory,
            "forwardfill": SimpleImputeFactory,
            "auto": SimpleImputeFactory,
        }

    def create_imputer(
        self,
        strategy: str,
        df: DataType,
        column: Optional[Union[Iterable, str]],
        fill_value: Optional[Any],
        strategy_params: Optional[Dict[str, Any]],
        **kwargs,
    ) -> AHandler:
        """
        Create an imputer based on the specified strategy.

        Args:
            strategy (str): The imputation strategy to use.
            df (DataType): The DataFrame on which to perform imputation.
            column (Optional[Union[Iterable, str]]): The column(s) to impute.
            fill_value (Optional[Any]): The value to use for imputation when strategy is 'constant'.
            strategy_params (Optional[Dict[str, Any]]): Additional parameters for the imputer.

        Raises:
            TypeError: If 'strategy' is not a string.
            ValueError: If 'strategy' is an empty string.
            TypeError: If 'strategy_params' is not a dict or None.
            RuntimeError: If the specified strategy is not supported.

        Returns:
            AHandler: The imputer instance based on the specified strategy.
        """
        if not isinstance(strategy, str):
            raise TypeError(
                f"'strategy' must be a string, got {type(strategy).__name__}."
            )
        if not strategy.strip():
            raise ValueError("'strategy' must not be an empty string.")
        if strategy_params is not None and not isinstance(strategy_params, dict):
            raise TypeError(
                f"'strategy_params' must be a dict or None, got "
                f"{type(strategy_params).__name__}."
            )
        if strategy not in self._methods:
            raise RuntimeError(
                f"Unsupported strategy '{strategy}'."
                f"Supported strategies are: {list(self._methods.keys())}"
            )

        operator_factory = self._methods[strategy]()
        operator_class = operator_factory.get_handler(df)

        params = {
            "impute_strategy": strategy,
            "column": column,
            "fill_value": fill_value,
            "strategy_params": strategy_params,
        }

        params.update(kwargs)

        init_params, accepts_var_keyword = Structs.get_class_init_params(operator_class)

        if accepts_var_keyword:
            atts = params
        else:
            atts = {key: value for key, value in params.items() if key in init_params}
            self._warn_dropped_kwargs(
                strategy,
                operator_class,
                init_params,
                kwargs,
                fill_value,
                strategy_params,
            )

        operator = operator_class(**atts)

        return operator

    @staticmethod
    def _warn_dropped_kwargs(
        strategy: str,
        operator_class: type,
        init_params: set,
        kwargs: Dict[str, Any],
        fill_value: Optional[Any],
        strategy_params: Optional[Dict[str, Any]],
    ) -> None:
        """
        Warn about user-supplied arguments that the selected handler does not
        accept and were silently dropped (commonly typos, e.g. ``n_neighbours``
        instead of ``n_neighbors``).

        Framework scaffolding (``impute_strategy``/``column``) is never reported.
        ``fill_value`` and ``strategy_params`` are reported only when the user
        actually set them, since they default to ``None`` on every call.
        """
        user_supplied: Dict[str, Any] = dict(kwargs)
        if fill_value is not None:
            user_supplied["fill_value"] = fill_value
        if strategy_params is not None:
            user_supplied["strategy_params"] = strategy_params

        dropped = [key for key in user_supplied if key not in init_params]
        if not dropped:
            return

        accepted = sorted(init_params)
        warnings.warn(
            f"Ignoring unexpected keyword argument(s) {dropped} for strategy "
            f"'{strategy}' (handler '{operator_class.__name__}'). They were dropped "
            f"and had no effect — check for typos. "
            f"Accepted parameters: {accepted}.",
            stacklevel=3,
        )
